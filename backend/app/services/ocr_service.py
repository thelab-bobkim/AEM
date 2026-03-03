"""
OCR 서비스 - Google Vision API를 이용한 영수증 텍스트 분석
"""
import re
import json
import logging
from typing import Optional
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class OCRService:

    def analyze_receipt(self, image_path: str) -> dict:
        """
        영수증 이미지 분석 (Google Vision API)
        실제 서비스에서는 GOOGLE_APPLICATION_CREDENTIALS 환경변수 설정 필요
        """
        try:
            from google.cloud import vision
            client = vision.ImageAnnotatorClient()

            with open(image_path, "rb") as f:
                content = f.read()

            image = vision.Image(content=content)
            response = client.text_detection(image=image)

            if response.error.message:
                raise Exception(f"Google Vision API 오류: {response.error.message}")

            raw_text = response.text_annotations[0].description if response.text_annotations else ""
            logger.info(f"OCR 분석 완료: {len(raw_text)} 글자 추출")

            return self._parse_receipt_text(raw_text)

        except ImportError:
            logger.warning("google-cloud-vision 패키지 미설치. 모의 OCR 결과 반환.")
            return self._mock_ocr_result()
        except Exception as e:
            logger.error(f"OCR 분석 실패: {str(e)}")
            raise

    def _parse_receipt_text(self, raw_text: str) -> dict:
        """OCR로 추출된 텍스트에서 경비 정보 파싱"""
        result = {
            "merchant_name": None,
            "amount": None,
            "vat": None,
            "transaction_date": None,
            "approval_number": None,
            "raw_text": raw_text,
            "confidence": 0.0,
        }

        lines = [line.strip() for line in raw_text.split("\n") if line.strip()]

        # 상호명 추출 (첫 번째 또는 두 번째 줄)
        if lines:
            result["merchant_name"] = lines[0]

        # 금액 추출 (숫자+원 패턴)
        amount_pattern = re.compile(r"합\s*계\s*[:\s]*([0-9,]+)\s*원?", re.IGNORECASE)
        total_pattern = re.compile(r"총\s*금\s*액\s*[:\s]*([0-9,]+)\s*원?", re.IGNORECASE)
        price_pattern = re.compile(r"([0-9]{1,3}(?:,[0-9]{3})+)\s*원")

        for pattern in [amount_pattern, total_pattern]:
            match = pattern.search(raw_text)
            if match:
                amount_str = match.group(1).replace(",", "")
                result["amount"] = int(amount_str)
                break

        if not result["amount"]:
            amounts = price_pattern.findall(raw_text)
            if amounts:
                # 가장 큰 금액을 합계로 가정
                result["amount"] = max(int(a.replace(",", "")) for a in amounts)

        # 부가세 추출
        vat_pattern = re.compile(r"부\s*가\s*세\s*[:\s]*([0-9,]+)\s*원?", re.IGNORECASE)
        vat_match = vat_pattern.search(raw_text)
        if vat_match:
            result["vat"] = int(vat_match.group(1).replace(",", ""))
        elif result["amount"]:
            # 부가세 10% 자동 계산 (일반과세자의 경우)
            result["vat"] = int(result["amount"] / 11)

        # 날짜 추출
        date_patterns = [
            r"(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})\s+(\d{1,2}):(\d{2}):?(\d{2})?",
            r"(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})",
            r"(\d{2})[.\-/](\d{1,2})[.\-/](\d{1,2})\s+(\d{1,2}):(\d{2})",
        ]
        for dp in date_patterns:
            match = re.search(dp, raw_text)
            if match:
                result["transaction_date"] = match.group(0)
                break

        # 승인번호 추출
        approval_pattern = re.compile(r"승\s*인\s*번\s*호\s*[:\s]*([0-9]{8,12})", re.IGNORECASE)
        approval_match = approval_pattern.search(raw_text)
        if approval_match:
            result["approval_number"] = approval_match.group(1)

        # 신뢰도 계산
        filled = sum(1 for v in [
            result["merchant_name"], result["amount"],
            result["transaction_date"], result["approval_number"]
        ] if v)
        result["confidence"] = filled / 4

        return result

    def _mock_ocr_result(self) -> dict:
        """테스트용 모의 OCR 결과"""
        return {
            "merchant_name": "테스트 식당",
            "amount": 55000,
            "vat": 5000,
            "transaction_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "approval_number": "12345678",
            "raw_text": "[OCR 모의 결과 - 실제 서비스 시 Google Vision API 사용]",
            "confidence": 0.75,
        }

    @staticmethod
    def cross_check(ocr_result: dict, db_transaction: dict) -> dict:
        """
        OCR 결과와 DB 카드 내역 교차 검증
        Returns: {matched: bool, discrepancies: list}
        """
        discrepancies = []

        # 금액 검증 (10% 오차 허용)
        if ocr_result.get("amount") and db_transaction.get("amount"):
            ocr_amount = int(ocr_result["amount"])
            db_amount = int(db_transaction["amount"])
            if abs(ocr_amount - db_amount) > db_amount * 0.1:
                discrepancies.append({
                    "field": "amount",
                    "ocr_value": ocr_amount,
                    "db_value": db_amount,
                    "message": f"금액 불일치: OCR({ocr_amount:,}원) ≠ 카드내역({db_amount:,}원)"
                })

        # 상호명 간단 비교 (퍼지 매칭)
        if ocr_result.get("merchant_name") and db_transaction.get("merchant_name"):
            ocr_name = ocr_result["merchant_name"]
            db_name = db_transaction["merchant_name"]
            if ocr_name not in db_name and db_name not in ocr_name:
                discrepancies.append({
                    "field": "merchant_name",
                    "ocr_value": ocr_name,
                    "db_value": db_name,
                    "message": f"상호명 불일치: OCR({ocr_name}) ≠ 카드내역({db_name})"
                })

        return {
            "matched": len(discrepancies) == 0,
            "discrepancies": discrepancies
        }
