from sqlalchemy import Column, String, Numeric, DateTime, Enum, Text, ForeignKey, Boolean, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
import enum
from datetime import datetime
from app.database import Base


class TransactionStatus(str, enum.Enum):
    READY = "READY"           # 미처리 (영수증 미첨부 등)
    PENDING = "PENDING"       # 처리 대기 중
    SUBMITTED = "SUBMITTED"   # 다우오피스 상신 완료
    APPROVED = "APPROVED"     # 결재 완료
    REJECTED = "REJECTED"     # 반려
    BATCH_READY = "BATCH_READY"  # 배치 상신 대기


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    card_id = Column(UUID(as_uuid=True), ForeignKey("cards.id"), nullable=False)

    # 결제 정보
    merchant_name = Column(String(200), nullable=False)         # 상호명
    merchant_category = Column(String(100))                     # 업종
    amount = Column(Numeric(12, 0), nullable=False)             # 결제금액 (원)
    vat = Column(Numeric(12, 0), default=0)                     # 부가세
    transaction_date = Column(DateTime, nullable=False)         # 결제일시
    approval_number = Column(String(50))                        # 승인번호

    # 분류 정보
    account_code = Column(String(50))                           # 계정과목 코드
    account_name = Column(String(100))                          # 계정과목명 (소모품비, 복리후생비 등)
    description = Column(Text)                                  # 내역 설명
    project_code = Column(String(50))                           # 프로젝트 코드 (있을 경우)

    # 영수증 파일
    receipt_path = Column(String(500))                          # 영수증 이미지 경로 (S3 또는 로컬)
    receipt_ocr_raw = Column(Text)                              # OCR 원본 결과 (JSON)
    ocr_verified = Column(Boolean, default=False)               # OCR 검증 완료 여부

    # 다우오피스 연동
    status = Column(Enum(TransactionStatus), default=TransactionStatus.READY)
    daou_document_id = Column(String(200))                      # 다우오피스 결재문서 ID
    daou_form_code = Column(String(100))                        # 적용된 결재양식 코드
    daou_submitted_at = Column(DateTime)                        # 상신 일시
    daou_approved_at = Column(DateTime)                         # 결재 완료 일시
    daou_rejected_reason = Column(Text)                         # 반려 사유

    # 배치 처리
    batch_id = Column(UUID(as_uuid=True))                       # 배치 상신 그룹 ID

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    card = relationship("Card", back_populates="transactions")

    def __repr__(self):
        return f"<Transaction {self.merchant_name} {self.amount}원 ({self.status})>"
