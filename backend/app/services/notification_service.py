"""
알림 서비스 - Telegram / 이메일 알림
"""
import logging
import httpx
from app.config import settings

logger = logging.getLogger(__name__)


class NotificationService:

    @staticmethod
    def send_telegram(message: str) -> bool:
        """Telegram 봇으로 알림 발송"""
        if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
            logger.warning("Telegram 설정 미완료 - 알림 스킵")
            return False
        try:
            url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
            response = httpx.post(
                url,
                json={
                    "chat_id": settings.TELEGRAM_CHAT_ID,
                    "text": message,
                    "parse_mode": "HTML",
                },
                timeout=10.0,
            )
            response.raise_for_status()
            logger.info("Telegram 알림 발송 성공")
            return True
        except Exception as e:
            logger.error(f"Telegram 알림 발송 실패: {str(e)}")
            return False

    @staticmethod
    def notify_receipt_mismatch(employee_name: str, merchant: str, amount: int, issues: list):
        """영수증 불일치 알림"""
        issue_text = "\n".join(f"  - {i['message']}" for i in issues)
        msg = (
            f"⚠️ <b>영수증 검증 불일치</b>\n"
            f"직원: {employee_name}\n"
            f"상호: {merchant}\n"
            f"금액: {amount:,}원\n"
            f"불일치 항목:\n{issue_text}\n"
            f"→ 앱에서 확인 후 수정 바랍니다."
        )
        NotificationService.send_telegram(msg)

    @staticmethod
    def notify_document_approved(employee_name: str, doc_title: str, amount: int):
        """결재 승인 알림"""
        msg = (
            f"✅ <b>경비 결재 승인</b>\n"
            f"직원: {employee_name}\n"
            f"문서: {doc_title}\n"
            f"금액: {amount:,}원"
        )
        NotificationService.send_telegram(msg)

    @staticmethod
    def notify_document_rejected(employee_name: str, doc_title: str, reason: str):
        """결재 반려 알림"""
        msg = (
            f"❌ <b>경비 결재 반려</b>\n"
            f"직원: {employee_name}\n"
            f"문서: {doc_title}\n"
            f"반려 사유: {reason}"
        )
        NotificationService.send_telegram(msg)

    @staticmethod
    def notify_pending_reminder(employee_name: str, count: int):
        """미청구 내역 알림"""
        msg = (
            f"📋 <b>경비 처리 독려 알림</b>\n"
            f"직원: {employee_name}\n"
            f"미청구 건수: {count}건\n"
            f"→ 앱에서 영수증을 첨부하고 경비를 청구해 주세요."
        )
        NotificationService.send_telegram(msg)
