"""
OCR 테스트 라우터 - 영수증 이미지 분석 단독 테스트
"""
import os
import uuid
import logging
from fastapi import APIRouter, UploadFile, File, Depends
from app.services.ocr_service import OCRService
from app.schemas.daou import OCRResult
from app.utils.auth import get_current_employee
from app.models.mapping import Employee
from app.config import settings

router = APIRouter(prefix="/ocr", tags=["OCR 분석"])
logger = logging.getLogger(__name__)


@router.post("/analyze", response_model=OCRResult, summary="영수증 OCR 분석 테스트")
async def analyze_receipt_test(
    file: UploadFile = File(..., description="영수증 이미지 파일 (JPG/PNG)"),
    current_employee: Employee = Depends(get_current_employee),
):
    """영수증 이미지를 업로드하여 OCR 결과를 확인합니다."""
    upload_dir = settings.UPLOAD_DIR
    os.makedirs(upload_dir, exist_ok=True)

    ext = os.path.splitext(file.filename or ".jpg")[1].lower() or ".jpg"
    tmp_path = os.path.join(upload_dir, f"ocr_test_{uuid.uuid4()}{ext}")

    content = await file.read()
    with open(tmp_path, "wb") as f:
        f.write(content)

    ocr_svc = OCRService()
    try:
        result = ocr_svc.analyze_receipt(tmp_path)
        return OCRResult(**result)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
