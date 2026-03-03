from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from uuid import UUID
from decimal import Decimal
from app.models.transaction import TransactionStatus


class TransactionBase(BaseModel):
    merchant_name: str
    merchant_category: Optional[str] = None
    amount: Decimal
    vat: Optional[Decimal] = Decimal(0)
    transaction_date: datetime
    approval_number: Optional[str] = None
    account_code: Optional[str] = None
    account_name: Optional[str] = None
    description: Optional[str] = None
    project_code: Optional[str] = None


class TransactionCreate(TransactionBase):
    card_id: UUID


class TransactionUpdate(BaseModel):
    merchant_name: Optional[str] = None
    merchant_category: Optional[str] = None
    amount: Optional[Decimal] = None
    vat: Optional[Decimal] = None
    account_code: Optional[str] = None
    account_name: Optional[str] = None
    description: Optional[str] = None
    project_code: Optional[str] = None


class TransactionResponse(TransactionBase):
    id: UUID
    card_id: UUID
    status: TransactionStatus
    receipt_path: Optional[str] = None
    ocr_verified: bool
    daou_document_id: Optional[str] = None
    daou_submitted_at: Optional[datetime] = None
    daou_approved_at: Optional[datetime] = None
    daou_rejected_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TransactionListResponse(BaseModel):
    total: int
    items: List[TransactionResponse]


class BatchSubmitRequest(BaseModel):
    transaction_ids: List[UUID]
    title: Optional[str] = None  # 결재 문서 제목 (미입력 시 자동 생성)
    description: Optional[str] = None


class SubmitResult(BaseModel):
    transaction_id: UUID
    success: bool
    daou_document_id: Optional[str] = None
    error: Optional[str] = None


class BatchSubmitResponse(BaseModel):
    success_count: int
    fail_count: int
    results: List[SubmitResult]
