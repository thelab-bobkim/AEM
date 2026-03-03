"""
다우오피스 결재 콜백 수신 라우터
callbackUrl에 등록된 URL로 결재 승인/반려 이벤트가 전달됩니다.
"""
import logging
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from datetime import datetime

from app.database import get_db
from app.models.transaction import Transaction, TransactionStatus
from app.schemas.daou import DaouCallbackPayload
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/callbacks", tags=["콜백"])
logger = logging.getLogger(__name__)


@router.post("/daou", summary="다우오피스 결재 콜백")
async def daou_callback(
    request: Request,
    db: Session = Depends(get_db),
):
    """
    다우오피스에서 결재 완료/반려 시 호출되는 웹훅 엔드포인트
    """
    try:
        payload_data = await request.json()
        logger.info(f"다우오피스 콜백 수신: {payload_data}")
        payload = DaouCallbackPayload(**payload_data)
    except Exception as e:
        logger.error(f"콜백 파싱 실패: {str(e)}")
        raise HTTPException(status_code=400, detail="잘못된 콜백 데이터")

    # 해당 결재 문서 ID로 거래내역 조회
    transactions = (
        db.query(Transaction)
        .filter(Transaction.daou_document_id == payload.document_id)
        .all()
    )

    if not transactions:
        logger.warning(f"콜백 - 문서 ID 없음: {payload.document_id}")
        return {"status": "ignored", "reason": "no matching transactions"}

    # 결재 상태 업데이트
    if payload.status == "APPROVED":
        for tx in transactions:
            tx.status = TransactionStatus.APPROVED
            tx.daou_approved_at = payload.approved_at or datetime.utcnow()

        # 알림 발송 (첫 번째 트랜잭션 기준)
        first_tx = transactions[0]
        if first_tx.card and first_tx.card.owner_name:
            total_amount = sum(int(t.amount) for t in transactions)
            NotificationService.notify_document_approved(
                employee_name=first_tx.card.owner_name,
                doc_title=f"결재문서 {payload.document_id}",
                amount=total_amount,
            )

    elif payload.status == "REJECTED":
        for tx in transactions:
            tx.status = TransactionStatus.REJECTED
            tx.daou_rejected_reason = payload.reason or "사유 미기재"

        first_tx = transactions[0]
        if first_tx.card and first_tx.card.owner_name:
            NotificationService.notify_document_rejected(
                employee_name=first_tx.card.owner_name,
                doc_title=f"결재문서 {payload.document_id}",
                reason=payload.reason or "사유 미기재",
            )

    db.commit()
    logger.info(f"콜백 처리 완료: {payload.document_id} → {payload.status} ({len(transactions)}건)")
    return {"status": "ok", "updated_count": len(transactions)}
