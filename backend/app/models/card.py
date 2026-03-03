from sqlalchemy import Column, String, Boolean, DateTime, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
import enum
from datetime import datetime
from app.database import Base


class CardType(str, enum.Enum):
    CORPORATE = "CORPORATE"   # 법인카드
    PERSONAL = "PERSONAL"     # 개인카드


class Card(Base):
    __tablename__ = "cards"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    card_number_masked = Column(String(20), nullable=False)   # 마스킹된 카드번호 (예: 1234-****-****-5678)
    card_alias = Column(String(100))                          # 카드 별칭
    card_type = Column(Enum(CardType), nullable=False)        # 법인카드 / 개인카드
    owner_employee_id = Column(String(100), nullable=False)   # 카드 소유자 사원번호
    owner_name = Column(String(100), nullable=False)          # 카드 소유자 이름
    is_active = Column(Boolean, default=True)                 # 사용 여부
    api_connected = Column(Boolean, default=False)            # API 연동 여부
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    transactions = relationship("Transaction", back_populates="card", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Card {self.card_alias} ({self.card_type}) - {self.owner_name}>"
