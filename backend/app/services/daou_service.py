"""
다우오피스 API 연동 서비스
- Access Token 발급 및 갱신
- 결재 문서 상신
- 결재 상태 조회
"""
import httpx
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict
from sqlalchemy.orm import Session

from app.config import settings
from app.models.mapping import DaouToken
from app.schemas.daou import DaouApprovalLine

logger = logging.getLogger(__name__)


class DaouService:
    BASE_URL = settings.DAOU_BASE_URL

    def __init__(self, db: Session):
        self.db = db
        self._access_token: Optional[str] = None

    # ──────────────────────────────────────────────
    # 토큰 관리
    # ──────────────────────────────────────────────
    def get_valid_token(self) -> str:
        """유효한 Access Token을 반환 (필요 시 갱신)"""
        token_record = (
            self.db.query(DaouToken)
            .filter(DaouToken.expires_at > datetime.utcnow())
            .order_by(DaouToken.created_at.desc())
            .first()
        )
        if token_record:
            return token_record.access_token

        # 토큰이 없거나 만료 → 재발급
        return self._issue_new_token()

    def _issue_new_token(self) -> str:
        """다우오피스에서 새 Access Token 발급"""
        try:
            response = httpx.post(
                f"{self.BASE_URL}/oauth/token",
                data={
                    "grant_type": "client_credentials",
                    "client_id": settings.DAOU_CLIENT_ID,
                    "client_secret": settings.DAOU_CLIENT_SECRET,
                },
                timeout=30.0,
            )
            response.raise_for_status()
            data = response.json()

            expires_at = datetime.utcnow() + timedelta(seconds=data.get("expires_in", 3600))
            token_record = DaouToken(
                access_token=data["access_token"],
                token_type=data.get("token_type", "Bearer"),
                expires_at=expires_at,
            )
            self.db.add(token_record)
            self.db.commit()

            logger.info("다우오피스 Access Token 발급 성공")
            return data["access_token"]

        except httpx.HTTPStatusError as e:
            logger.error(f"다우오피스 토큰 발급 실패: {e.response.text}")
            raise Exception(f"다우오피스 인증 실패: {e.response.status_code}")
        except Exception as e:
            logger.error(f"다우오피스 토큰 발급 중 오류: {str(e)}")
            raise

    def _get_headers(self) -> Dict:
        token = self.get_valid_token()
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8",
            "Accept": "application/json",
        }

    # ──────────────────────────────────────────────
    # 결재 문서 상신
    # ──────────────────────────────────────────────
    def submit_expense_document(
        self,
        form_code: str,
        title: str,
        content_html: str,
        drafter_user_id: str,
        approval_lines: Optional[List[DaouApprovalLine]] = None,
        callback_url: Optional[str] = None,
    ) -> Dict:
        """
        경비 처리 결재 문서 상신
        POST /public/v4/approval/document
        """
        payload = {
            "formCode": form_code,
            "title": title,
            "content": content_html,
            "drafterUserId": drafter_user_id,
        }

        if approval_lines:
            payload["approvalLines"] = [
                {
                    "userId": line.user_id,
                    "step": line.step,
                    "type": line.type,
                }
                for line in approval_lines
            ]

        if callback_url or settings.DAOU_CALLBACK_URL:
            payload["callbackUrl"] = callback_url or settings.DAOU_CALLBACK_URL

        try:
            response = httpx.post(
                f"{self.BASE_URL}/public/v4/approval/document",
                json=payload,
                headers=self._get_headers(),
                timeout=30.0,
            )
            response.raise_for_status()
            result = response.json()
            logger.info(f"결재 문서 상신 성공: {result.get('documentId')}")
            return result

        except httpx.HTTPStatusError as e:
            logger.error(f"결재 문서 상신 실패 [{e.response.status_code}]: {e.response.text}")
            raise Exception(f"결재 상신 실패: {e.response.text}")
        except Exception as e:
            logger.error(f"결재 문서 상신 중 오류: {str(e)}")
            raise

    def get_document_status(self, document_id: str) -> Dict:
        """결재 문서 상태 조회"""
        try:
            response = httpx.get(
                f"{self.BASE_URL}/public/v4/approval/document/{document_id}",
                headers=self._get_headers(),
                timeout=30.0,
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"문서 상태 조회 실패 [{document_id}]: {str(e)}")
            raise

    # ──────────────────────────────────────────────
    # HTML 결재 내용 생성 (개인/법인카드 구분)
    # ──────────────────────────────────────────────
    @staticmethod
    def build_expense_content_html(transactions: list, card_type: str) -> str:
        """
        결재 문서용 HTML 테이블 생성
        transactions: Transaction 모델 리스트
        card_type: 'CORPORATE' | 'PERSONAL'
        """
        card_label = "법인카드" if card_type == "CORPORATE" else "개인카드"
        total_amount = sum(int(t.amount) for t in transactions)
        total_vat = sum(int(t.vat or 0) for t in transactions)

        rows = ""
        for i, t in enumerate(transactions, 1):
            rows += f"""
            <tr>
                <td style="text-align:center; padding:6px; border:1px solid #ddd;">{i}</td>
                <td style="padding:6px; border:1px solid #ddd;">{t.transaction_date.strftime('%Y-%m-%d %H:%M')}</td>
                <td style="padding:6px; border:1px solid #ddd;">{t.merchant_name}</td>
                <td style="padding:6px; border:1px solid #ddd;">{t.account_name or '-'}</td>
                <td style="text-align:right; padding:6px; border:1px solid #ddd;">{int(t.amount):,}원</td>
                <td style="text-align:right; padding:6px; border:1px solid #ddd;">{int(t.vat or 0):,}원</td>
                <td style="padding:6px; border:1px solid #ddd;">{t.description or '-'}</td>
            </tr>"""

        html = f"""
        <div style="font-family: '맑은 고딕', Arial, sans-serif; font-size: 13px;">
            <h3 style="color: #2c3e50;">경비 처리 요청 [{card_label}]</h3>
            <table style="width:100%; border-collapse:collapse; margin-top:10px;">
                <thead>
                    <tr style="background-color:#3498db; color:white;">
                        <th style="padding:8px; border:1px solid #ddd; width:40px;">No</th>
                        <th style="padding:8px; border:1px solid #ddd;">결제일시</th>
                        <th style="padding:8px; border:1px solid #ddd;">상호명</th>
                        <th style="padding:8px; border:1px solid #ddd;">계정과목</th>
                        <th style="padding:8px; border:1px solid #ddd;">금액</th>
                        <th style="padding:8px; border:1px solid #ddd;">부가세</th>
                        <th style="padding:8px; border:1px solid #ddd;">비고</th>
                    </tr>
                </thead>
                <tbody>
                    {rows}
                </tbody>
                <tfoot>
                    <tr style="background-color:#ecf0f1; font-weight:bold;">
                        <td colspan="4" style="text-align:right; padding:8px; border:1px solid #ddd;">합계</td>
                        <td style="text-align:right; padding:8px; border:1px solid #ddd; color:#e74c3c;">{total_amount:,}원</td>
                        <td style="text-align:right; padding:8px; border:1px solid #ddd;">{total_vat:,}원</td>
                        <td style="border:1px solid #ddd;"></td>
                    </tr>
                </tfoot>
            </table>
            <p style="margin-top:10px; color:#7f8c8d; font-size:12px;">
                * 영수증 첨부 파일 확인 부탁드립니다. | 카드 구분: {card_label}
            </p>
        </div>
        """
        return html
