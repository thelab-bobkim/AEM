from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from uuid import UUID
from app.models.card import CardType


class CardBase(BaseModel):
    card_number_masked: str = Field(..., example="1234-****-****-5678")
    card_alias: Optional[str] = Field(None, example="법인카드 1번")
    card_type: CardType
    owner_employee_id: str
    owner_name: str
    api_connected: bool = False


class CardCreate(CardBase):
    pass


class CardUpdate(BaseModel):
    card_alias: Optional[str] = None
    is_active: Optional[bool] = None
    api_connected: Optional[bool] = None


class CardResponse(CardBase):
    id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
