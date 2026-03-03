from sqlalchemy import Column, String, DateTime, Boolean, Text, Enum
from sqlalchemy.dialects.postgresql import UUID
import uuid
import enum
from datetime import datetime
from app.database import Base


class CardTypeForMapping(str, enum.Enum):
    CORPORATE = "CORPORATE"
    PERSONAL = "PERSONAL"
    ALL = "ALL"


class AccountMapping(Base):
    """다우오피스 계정과목 및 결재양식 매핑 테이블"""
    __tablename__ = "account_mappings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    account_code = Column(String(50), nullable=False, unique=True)   # 계정과목 코드
    account_name = Column(String(100), nullable=False)               # 계정과목명
    daou_form_code = Column(String(100), nullable=False)             # 다우오피스 결재양식 코드
    card_type = Column(Enum(CardTypeForMapping), default=CardTypeForMapping.ALL)  # 적용 카드 유형
    merchant_keywords = Column(Text)                                  # 자동 분류 키워드 (쉼표 구분)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Employee(Base):
    """직원 테이블 (다우오피스 사원 정보)"""
    __tablename__ = "employees"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(String(50), nullable=False, unique=True)    # 사원번호
    name = Column(String(100), nullable=False)                       # 이름
    email = Column(String(200))                                      # 이메일
    department = Column(String(100))                                 # 부서
    daou_user_id = Column(String(100))                               # 다우오피스 사용자 ID
    is_admin = Column(Boolean, default=False)                        # 관리자 여부
    is_active = Column(Boolean, default=True)
    hashed_password = Column(String(200))                            # 로그인 비밀번호
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DaouToken(Base):
    """다우오피스 API 토큰 관리"""
    __tablename__ = "daou_tokens"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    access_token = Column(Text, nullable=False)
    token_type = Column(String(50), default="Bearer")
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
