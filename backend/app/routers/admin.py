"""
관리자 대시보드 라우터
"""
import logging
from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.card import Card
from app.models.transaction import Transaction, TransactionStatus
from app.models.mapping import Employee
from app.utils.auth import get_current_admin
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/admin", tags=["관리자 대시보드"])
logger = logging.getLogger(__name__)


@router.get("/summary", summary="전체 경비 요약")
def get_summary(
    db: Session = Depends(get_db),
    _: Employee = Depends(get_current_admin),
):
    """대시보드 요약 정보"""
    total_transactions = db.query(func.count(Transaction.id)).scalar()
    pending_count = db.query(func.count(Transaction.id)).filter(
        Transaction.status == TransactionStatus.PENDING
    ).scalar()
    ready_count = db.query(func.count(Transaction.id)).filter(
        Transaction.status == TransactionStatus.READY
    ).scalar()
    submitted_count = db.query(func.count(Transaction.id)).filter(
        Transaction.status == TransactionStatus.SUBMITTED
    ).scalar()
    approved_count = db.query(func.count(Transaction.id)).filter(
        Transaction.status == TransactionStatus.APPROVED
    ).scalar()

    # 이번달 합계
    now = datetime.utcnow()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    monthly_total = db.query(func.sum(Transaction.amount)).filter(
        Transaction.transaction_date >= month_start,
        Transaction.status == TransactionStatus.APPROVED,
    ).scalar() or 0

    return {
        "total_transactions": total_transactions,
        "status_counts": {
            "ready": ready_count,
            "pending": pending_count,
            "submitted": submitted_count,
            "approved": approved_count,
        },
        "monthly_approved_amount": int(monthly_total),
        "month": now.strftime("%Y-%m"),
    }


@router.get("/pending-employees", summary="미처리 직원 목록")
def get_pending_employees(
    db: Session = Depends(get_db),
    _: Employee = Depends(get_current_admin),
):
    """미처리 내역이 있는 직원 목록"""
    result = (
        db.query(
            Card.owner_employee_id,
            Card.owner_name,
            func.count(Transaction.id).label("pending_count"),
            func.sum(Transaction.amount).label("pending_amount"),
        )
        .join(Transaction, Transaction.card_id == Card.id)
        .filter(Transaction.status.in_([TransactionStatus.READY, TransactionStatus.PENDING]))
        .group_by(Card.owner_employee_id, Card.owner_name)
        .all()
    )

    return [
        {
            "employee_id": r.owner_employee_id,
            "name": r.owner_name,
            "pending_count": r.pending_count,
            "pending_amount": int(r.pending_amount or 0),
        }
        for r in result
    ]


@router.post("/send-reminder", summary="미처리 내역 독려 알림 발송")
def send_reminder(
    employee_ids: Optional[List[str]] = Query(None),
    db: Session = Depends(get_db),
    _: Employee = Depends(get_current_admin),
):
    """지정한 직원(또는 전체)에게 미처리 내역 독려 알림을 발송합니다."""
    query = (
        db.query(
            Card.owner_employee_id,
            Card.owner_name,
            func.count(Transaction.id).label("pending_count"),
        )
        .join(Transaction, Transaction.card_id == Card.id)
        .filter(Transaction.status.in_([TransactionStatus.READY, TransactionStatus.PENDING]))
        .group_by(Card.owner_employee_id, Card.owner_name)
    )
    if employee_ids:
        query = query.filter(Card.owner_employee_id.in_(employee_ids))

    rows = query.all()
    sent = 0
    for row in rows:
        NotificationService.notify_pending_reminder(
            employee_name=row.owner_name,
            count=row.pending_count,
        )
        sent += 1

    return {"sent_count": sent, "message": f"{sent}명에게 독려 알림을 발송했습니다."}
