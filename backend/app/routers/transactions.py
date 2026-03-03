"""
거래내역 관련 API 라우터
- 내역 조회, 등록, 수정
- 배치 상신 처리
"""
import os
import uuid
import logging
from datetime import datetime
from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.card import Card
from app.models.transaction import Transaction, TransactionStatus
from app.models.mapping import Employee
from app.schemas.transaction import (
    TransactionCreate, TransactionUpdate, TransactionResponse,
    TransactionListResponse, BatchSubmitRequest, BatchSubmitResponse, SubmitResult
)
from app.services.daou_service import DaouService
from app.services.ocr_service import OCRService
from app.services.notification_service import NotificationService
from app.utils.auth import get_current_employee, get_current_admin
from app.utils.image_utils import resize_and_compress_image, is_valid_image
from app.config import settings

router = APIRouter(prefix="/transactions", tags=["거래내역"])
logger = logging.getLogger(__name__)
ocr_service = OCRService()


@router.get("/", response_model=TransactionListResponse, summary="거래내역 목록 조회")
def list_transactions(
    status_filter: Optional[TransactionStatus] = Query(None, alias="status"),
    card_id: Optional[UUID] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_employee: Employee = Depends(get_current_employee),
):
    query = db.query(Transaction).join(Card)

    if not current_employee.is_admin:
        query = query.filter(Card.owner_employee_id == current_employee.employee_id)

    if status_filter:
        query = query.filter(Transaction.status == status_filter)
    if card_id:
        query = query.filter(Transaction.card_id == card_id)
    if start_date:
        query = query.filter(Transaction.transaction_date >= start_date)
    if end_date:
        query = query.filter(Transaction.transaction_date <= end_date)

    total = query.count()
    items = query.order_by(Transaction.transaction_date.desc()).offset((page - 1) * size).limit(size).all()

    return {"total": total, "items": items}


@router.post("/", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED, summary="거래내역 수동 등록")
def create_transaction(
    tx_in: TransactionCreate,
    db: Session = Depends(get_db),
    current_employee: Employee = Depends(get_current_employee),
):
    # 카드 소유자 확인
    card = db.query(Card).filter(Card.id == tx_in.card_id).first()
    if not card:
        raise HTTPException(status_code=404, detail="카드를 찾을 수 없습니다.")
    if not current_employee.is_admin and card.owner_employee_id != current_employee.employee_id:
        raise HTTPException(status_code=403, detail="권한이 없습니다.")

    transaction = Transaction(**tx_in.model_dump())
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction


@router.get("/{tx_id}", response_model=TransactionResponse, summary="거래내역 상세")
def get_transaction(
    tx_id: UUID,
    db: Session = Depends(get_db),
    current_employee: Employee = Depends(get_current_employee),
):
    tx = db.query(Transaction).join(Card).filter(Transaction.id == tx_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="거래내역을 찾을 수 없습니다.")
    if not current_employee.is_admin and tx.card.owner_employee_id != current_employee.employee_id:
        raise HTTPException(status_code=403, detail="권한이 없습니다.")
    return tx


@router.put("/{tx_id}", response_model=TransactionResponse, summary="거래내역 수정")
def update_transaction(
    tx_id: UUID,
    tx_update: TransactionUpdate,
    db: Session = Depends(get_db),
    current_employee: Employee = Depends(get_current_employee),
):
    tx = db.query(Transaction).join(Card).filter(Transaction.id == tx_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="거래내역을 찾을 수 없습니다.")
    if not current_employee.is_admin and tx.card.owner_employee_id != current_employee.employee_id:
        raise HTTPException(status_code=403, detail="권한이 없습니다.")
    if tx.status in [TransactionStatus.SUBMITTED, TransactionStatus.APPROVED]:
        raise HTTPException(status_code=400, detail="이미 상신된 내역은 수정할 수 없습니다.")

    for field, value in tx_update.model_dump(exclude_unset=True).items():
        setattr(tx, field, value)
    db.commit()
    db.refresh(tx)
    return tx


@router.post("/{tx_id}/upload-receipt", response_model=TransactionResponse, summary="영수증 업로드 및 OCR 처리")
async def upload_receipt(
    tx_id: UUID,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_employee: Employee = Depends(get_current_employee),
):
    tx = db.query(Transaction).join(Card).filter(Transaction.id == tx_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="거래내역을 찾을 수 없습니다.")
    if not current_employee.is_admin and tx.card.owner_employee_id != current_employee.employee_id:
        raise HTTPException(status_code=403, detail="권한이 없습니다.")

    # 업로드 디렉토리 생성
    upload_dir = settings.UPLOAD_DIR
    os.makedirs(upload_dir, exist_ok=True)

    # 원본 파일 저장
    ext = os.path.splitext(file.filename or ".jpg")[1].lower() or ".jpg"
    raw_filename = f"{uuid.uuid4()}_raw{ext}"
    raw_path = os.path.join(upload_dir, raw_filename)

    content = await file.read()
    if len(content) > 20 * 1024 * 1024:  # 20MB 원본 제한
        raise HTTPException(status_code=400, detail="파일 크기가 너무 큽니다 (최대 20MB)")

    with open(raw_path, "wb") as f:
        f.write(content)

    # 이미지 리사이징/압축 (5MB 이하로)
    compressed_filename = f"{uuid.uuid4()}_receipt.jpg"
    compressed_path = os.path.join(upload_dir, compressed_filename)
    try:
        resize_and_compress_image(raw_path, compressed_path)
    except Exception:
        compressed_path = raw_path

    # OCR 분석
    ocr_result = {}
    try:
        ocr_result = ocr_service.analyze_receipt(compressed_path)

        # 교차 검증
        cross_check = OCRService.cross_check(
            ocr_result,
            {"amount": tx.amount, "merchant_name": tx.merchant_name}
        )
        if not cross_check["matched"]:
            NotificationService.notify_receipt_mismatch(
                employee_name=current_employee.name,
                merchant=tx.merchant_name,
                amount=int(tx.amount),
                issues=cross_check["discrepancies"]
            )
    except Exception as e:
        logger.warning(f"OCR 처리 실패: {str(e)}")

    # DB 업데이트
    tx.receipt_path = compressed_path
    tx.receipt_ocr_raw = str(ocr_result)
    tx.ocr_verified = ocr_result.get("confidence", 0) >= 0.5
    if tx.status == TransactionStatus.READY:
        tx.status = TransactionStatus.PENDING

    db.commit()
    db.refresh(tx)
    return tx


@router.post("/submit/single/{tx_id}", response_model=SubmitResult, summary="단건 결재 상신")
def submit_single(
    tx_id: UUID,
    db: Session = Depends(get_db),
    current_employee: Employee = Depends(get_current_employee),
):
    """개별 거래내역을 다우오피스에 결재 상신"""
    tx = db.query(Transaction).join(Card).filter(Transaction.id == tx_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="거래내역을 찾을 수 없습니다.")
    if not current_employee.is_admin and tx.card.owner_employee_id != current_employee.employee_id:
        raise HTTPException(status_code=403, detail="권한이 없습니다.")
    if tx.status == TransactionStatus.SUBMITTED:
        raise HTTPException(status_code=400, detail="이미 상신된 내역입니다.")

    daou = DaouService(db)
    try:
        content_html = DaouService.build_expense_content_html([tx], tx.card.card_type.value)
        title = f"[경비청구] {tx.merchant_name} {int(tx.amount):,}원 ({tx.transaction_date.strftime('%Y-%m-%d')})"
        result = daou.submit_expense_document(
            form_code=tx.daou_form_code or "EXPENSE_PERSONAL",
            title=title,
            content_html=content_html,
            drafter_user_id=current_employee.daou_user_id or current_employee.employee_id,
        )
        tx.status = TransactionStatus.SUBMITTED
        tx.daou_document_id = result.get("documentId")
        tx.daou_submitted_at = datetime.utcnow()
        db.commit()
        return SubmitResult(transaction_id=tx_id, success=True, daou_document_id=tx.daou_document_id)

    except Exception as e:
        logger.error(f"단건 상신 실패 [{tx_id}]: {str(e)}")
        return SubmitResult(transaction_id=tx_id, success=False, error=str(e))


@router.post("/submit/batch", response_model=BatchSubmitResponse, summary="배치 결재 상신")
def submit_batch(
    batch_req: BatchSubmitRequest,
    db: Session = Depends(get_db),
    current_employee: Employee = Depends(get_current_employee),
):
    """
    여러 거래내역을 하나의 결재 문서로 묶어 상신 (API 호출 횟수 절약)
    """
    transactions = []
    for tx_id in batch_req.transaction_ids:
        tx = db.query(Transaction).join(Card).filter(Transaction.id == tx_id).first()
        if tx and (current_employee.is_admin or tx.card.owner_employee_id == current_employee.employee_id):
            if tx.status not in [TransactionStatus.SUBMITTED, TransactionStatus.APPROVED]:
                transactions.append(tx)

    if not transactions:
        raise HTTPException(status_code=400, detail="상신 가능한 거래내역이 없습니다.")

    daou = DaouService(db)
    batch_uuid = uuid.uuid4()
    results = []
    success_count = 0
    fail_count = 0

    # 카드 유형별로 그룹핑
    corporate_txs = [t for t in transactions if t.card.card_type.value == "CORPORATE"]
    personal_txs = [t for t in transactions if t.card.card_type.value == "PERSONAL"]

    for group, card_type_label, form_code in [
        (corporate_txs, "CORPORATE", "EXPENSE_CORPORATE"),
        (personal_txs, "PERSONAL", "EXPENSE_PERSONAL"),
    ]:
        if not group:
            continue

        try:
            total_amount = sum(int(t.amount) for t in group)
            title = (
                batch_req.title
                or f"[경비청구-배치] {card_type_label} {len(group)}건 합계 {total_amount:,}원 "
                   f"({group[0].transaction_date.strftime('%Y-%m-%d')}~{group[-1].transaction_date.strftime('%Y-%m-%d')})"
            )
            content_html = DaouService.build_expense_content_html(group, card_type_label)
            result = daou.submit_expense_document(
                form_code=form_code,
                title=title,
                content_html=content_html,
                drafter_user_id=current_employee.daou_user_id or current_employee.employee_id,
            )
            doc_id = result.get("documentId")

            for tx in group:
                tx.status = TransactionStatus.SUBMITTED
                tx.daou_document_id = doc_id
                tx.daou_submitted_at = datetime.utcnow()
                tx.batch_id = batch_uuid
                results.append(SubmitResult(transaction_id=tx.id, success=True, daou_document_id=doc_id))
                success_count += 1

        except Exception as e:
            logger.error(f"배치 상신 실패 ({card_type_label}): {str(e)}")
            for tx in group:
                results.append(SubmitResult(transaction_id=tx.id, success=False, error=str(e)))
                fail_count += 1

    db.commit()
    return BatchSubmitResponse(success_count=success_count, fail_count=fail_count, results=results)
