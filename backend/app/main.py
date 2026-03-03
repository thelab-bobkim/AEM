"""
AEM - 경비관리 자동화 시스템
FastAPI Main Application
"""
import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import engine, Base

# 모든 모델 임포트 (테이블 자동 생성)
from app.models import Card, Transaction, AccountMapping, Employee, DaouToken  # noqa

from app.routers import cards, transactions, callbacks, auth, ocr, admin

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """애플리케이션 시작/종료 시 실행"""
    logger.info("🚀 AEM 경비관리 자동화 시스템 시작")
    # DB 테이블 자동 생성
    Base.metadata.create_all(bind=engine)
    logger.info("✅ 데이터베이스 테이블 생성/확인 완료")

    # 업로드 디렉토리 생성
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    yield
    logger.info("🛑 AEM 시스템 종료")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## 다우오피스 경비관리 자동화 시스템

### 주요 기능
- 🏦 **카드 관리**: 개인카드/법인카드 병행 관리
- 📄 **OCR 분석**: Google Vision API를 통한 영수증 자동 인식
- ✅ **결재 상신**: 다우오피스 OpenAPI 연동 자동 결재 상신
- 📊 **대시보드**: 관리자용 미처리 내역 모니터링
- 🔔 **알림**: Telegram을 통한 결재 상태 알림
    """,
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API 라우터 등록
API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(cards.router, prefix=API_PREFIX)
app.include_router(transactions.router, prefix=API_PREFIX)
app.include_router(callbacks.router, prefix=API_PREFIX)
app.include_router(ocr.router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)


@app.get("/", tags=["Health"])
def root():
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/api/docs",
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}
