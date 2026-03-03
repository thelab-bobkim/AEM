"""
카드 관련 API 라우터
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.database import get_db
from app.models.card import Card
from app.schemas.card import CardCreate, CardUpdate, CardResponse
from app.utils.auth import get_current_employee, get_current_admin
from app.models.mapping import Employee

router = APIRouter(prefix="/cards", tags=["카드 관리"])


@router.get("/", response_model=List[CardResponse], summary="카드 목록 조회")
def list_cards(
    db: Session = Depends(get_db),
    current_employee: Employee = Depends(get_current_employee),
):
    """현재 로그인한 직원의 카드 목록 또는 관리자는 전체 목록 조회"""
    if current_employee.is_admin:
        return db.query(Card).filter(Card.is_active == True).all()
    return (
        db.query(Card)
        .filter(
            Card.owner_employee_id == current_employee.employee_id,
            Card.is_active == True,
        )
        .all()
    )


@router.post("/", response_model=CardResponse, status_code=status.HTTP_201_CREATED, summary="카드 등록")
def create_card(
    card_in: CardCreate,
    db: Session = Depends(get_db),
    current_employee: Employee = Depends(get_current_employee),
):
    # 본인 카드만 등록 가능 (관리자는 전체 등록 가능)
    if not current_employee.is_admin:
        card_in.owner_employee_id = current_employee.employee_id
        card_in.owner_name = current_employee.name

    card = Card(**card_in.model_dump())
    db.add(card)
    db.commit()
    db.refresh(card)
    return card


@router.get("/{card_id}", response_model=CardResponse, summary="카드 상세 조회")
def get_card(
    card_id: UUID,
    db: Session = Depends(get_db),
    current_employee: Employee = Depends(get_current_employee),
):
    card = db.query(Card).filter(Card.id == card_id).first()
    if not card:
        raise HTTPException(status_code=404, detail="카드를 찾을 수 없습니다.")
    if not current_employee.is_admin and card.owner_employee_id != current_employee.employee_id:
        raise HTTPException(status_code=403, detail="권한이 없습니다.")
    return card


@router.put("/{card_id}", response_model=CardResponse, summary="카드 정보 수정")
def update_card(
    card_id: UUID,
    card_update: CardUpdate,
    db: Session = Depends(get_db),
    current_employee: Employee = Depends(get_current_employee),
):
    card = db.query(Card).filter(Card.id == card_id).first()
    if not card:
        raise HTTPException(status_code=404, detail="카드를 찾을 수 없습니다.")
    if not current_employee.is_admin and card.owner_employee_id != current_employee.employee_id:
        raise HTTPException(status_code=403, detail="권한이 없습니다.")

    for field, value in card_update.model_dump(exclude_unset=True).items():
        setattr(card, field, value)
    db.commit()
    db.refresh(card)
    return card


@router.delete("/{card_id}", status_code=status.HTTP_204_NO_CONTENT, summary="카드 삭제(비활성화)")
def delete_card(
    card_id: UUID,
    db: Session = Depends(get_db),
    current_employee: Employee = Depends(get_current_employee),
):
    card = db.query(Card).filter(Card.id == card_id).first()
    if not card:
        raise HTTPException(status_code=404, detail="카드를 찾을 수 없습니다.")
    if not current_employee.is_admin and card.owner_employee_id != current_employee.employee_id:
        raise HTTPException(status_code=403, detail="권한이 없습니다.")
    card.is_active = False
    db.commit()
