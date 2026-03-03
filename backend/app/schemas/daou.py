from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


class DaouTokenRequest(BaseModel):
    client_id: str
    client_secret: str


class DaouTokenResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int


class DaouApprovalLine(BaseModel):
    """다우오피스 결재선 정보"""
    user_id: str
    step: int
    type: str = "APPROVAL"  # APPROVAL, AGREEMENT, REFERENCE


class DaouDocumentSubmitRequest(BaseModel):
    """다우오피스 결재 문서 상신 요청"""
    form_code: str
    title: str
    content: str                                  # HTML 형식의 결재 내용
    approval_lines: Optional[List[DaouApprovalLine]] = None
    callback_url: Optional[str] = None


class DaouDocumentSubmitResponse(BaseModel):
    document_id: str
    status: str
    message: Optional[str] = None


class DaouCallbackPayload(BaseModel):
    """다우오피스 결재 콜백 페이로드"""
    document_id: str
    status: str         # APPROVED, REJECTED
    reason: Optional[str] = None
    approved_at: Optional[datetime] = None
    approver_name: Optional[str] = None


class OCRResult(BaseModel):
    """OCR 분석 결과"""
    merchant_name: Optional[str] = None
    amount: Optional[int] = None
    vat: Optional[int] = None
    transaction_date: Optional[str] = None
    approval_number: Optional[str] = None
    raw_text: str
    confidence: float = 0.0


class EmployeeLogin(BaseModel):
    employee_id: str
    password: str


class EmployeeCreate(BaseModel):
    employee_id: str
    name: str
    email: Optional[str] = None
    department: Optional[str] = None
    daou_user_id: Optional[str] = None
    is_admin: bool = False
    password: str


class EmployeeResponse(BaseModel):
    id: Any
    employee_id: str
    name: str
    email: Optional[str] = None
    department: Optional[str] = None
    is_admin: bool
    is_active: bool

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    employee: EmployeeResponse
