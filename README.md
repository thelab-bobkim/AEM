# AEM - 다우오피스 경비관리 자동화 시스템

[![Python](https://img.shields.io/badge/Python-3.11-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110-green)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61dafb)](https://reactjs.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791)](https://postgresql.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ed)](https://docker.com)

## 📌 시스템 개요

AWS Lightsail 기반의 **다우오피스 경비관리 자동화 시스템**입니다.

- 개인카드/법인카드 병행 처리
- Google Vision API OCR로 영수증 자동 인식
- 다우오피스 OpenAPI 연동으로 결재 자동 상신
- n8n 워크플로 자동화 (카드 내역 동기화, 독려 알림)
- PWA(모바일 앱) 지원

## 🗂️ 프로젝트 구조

```
AEM/
├── backend/                # FastAPI 백엔드
│   ├── app/
│   │   ├── models/         # DB 모델 (Card, Transaction, Employee ...)
│   │   ├── schemas/        # Pydantic 스키마
│   │   ├── routers/        # API 라우터 (cards, transactions, auth ...)
│   │   ├── services/       # 비즈니스 로직 (Daou, OCR, Notification)
│   │   └── utils/          # 유틸 (auth, image_utils)
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/               # React PWA 프론트엔드
│   ├── src/
│   │   ├── pages/          # 페이지 컴포넌트
│   │   ├── components/     # 공통 컴포넌트
│   │   ├── services/       # API 클라이언트
│   │   └── store/          # Zustand 상태관리
│   └── Dockerfile
├── nginx/                  # Nginx 리버스 프록시 설정
├── scripts/                # 배포 스크립트
├── docker-compose.yml      # 전체 서비스 오케스트레이션
└── .env.example            # 환경변수 템플릿
```

## 🚀 AWS Lightsail 배포 방법

### 1. 서버 접속
```bash
ssh ubuntu@43.203.181.195
```

### 2. 저장소 클론
```bash
git clone https://github.com/thelab-bobkim/AEM.git
cd AEM
```

### 3. 환경변수 설정
```bash
cp .env.example .env
nano .env   # 실제 값으로 수정
```

**필수 설정 항목:**
| 항목 | 설명 |
|------|------|
| `POSTGRES_PASSWORD` | DB 비밀번호 |
| `SECRET_KEY` | JWT 서명 키 (랜덤 문자열 32자 이상) |
| `DAOU_CLIENT_ID` | 다우오피스 API 클라이언트 ID |
| `DAOU_CLIENT_SECRET` | 다우오피스 API 클라이언트 시크릿 |
| `DAOU_CALLBACK_URL` | 결재 콜백 URL (`https://도메인/api/v1/callbacks/daou`) |

### 4. 배포 실행
```bash
chmod +x scripts/deploy.sh
./scripts/deploy.sh
```

### 5. 최초 관리자 계정 생성
```bash
curl -X POST http://localhost/api/v1/auth/init-admin \
  -H "Content-Type: application/json" \
  -d '{"employee_id":"admin","name":"관리자","password":"your_password","is_admin":true}'
```

## 🔌 API 주요 엔드포인트

### 인증
- `POST /api/v1/auth/login` - 로그인
- `POST /api/v1/auth/init-admin` - 최초 관리자 생성
- `POST /api/v1/auth/register` - 사원 등록 (관리자 전용)

### 카드 관리
- `GET /api/v1/cards/` - 카드 목록
- `POST /api/v1/cards/` - 카드 등록

### 거래내역
- `GET /api/v1/transactions/` - 내역 조회 (필터: status, date 등)
- `POST /api/v1/transactions/` - 수동 등록
- `POST /api/v1/transactions/{id}/upload-receipt` - 영수증 업로드 + OCR
- `POST /api/v1/transactions/submit/single/{id}` - 단건 결재 상신
- `POST /api/v1/transactions/submit/batch` - 배치 결재 상신

### 다우오피스 콜백
- `POST /api/v1/callbacks/daou` - 결재 승인/반려 웹훅

### 관리자
- `GET /api/v1/admin/summary` - 경비 요약
- `GET /api/v1/admin/pending-employees` - 미처리 직원 목록
- `POST /api/v1/admin/send-reminder` - 독려 알림 발송

## 📱 주요 기능 화면

| 화면 | 설명 |
|------|------|
| 대시보드 | 경비 현황 요약, 최근 거래내역 |
| 거래내역 | 필터/검색, 영수증 업로드, 배치 상신 |
| 영수증 등록 | 카메라 촬영 + OCR 자동 인식 |
| 카드 관리 | 개인/법인카드 등록 |
| 관리자 | 미처리 직원 목록, 독려 알림 |

## ⚙️ 다우오피스 설정

### 결재양식 코드 (formCode)
- `EXPENSE_PERSONAL` - 개인카드 경비처리
- `EXPENSE_CORPORATE` - 법인카드 경비처리

> 실제 다우오피스 관리자 페이지에서 결재양식 코드를 확인 후 `AccountMapping` 테이블에 등록하세요.

### API 호출 제한 관리
- 월 600회 제한 → **배치 상신 기능** 사용 권장
- 여러 건을 하나의 결재 문서로 묶어 상신 (`POST /transactions/submit/batch`)

## 🔔 알림 설정 (Telegram)

1. [@BotFather](https://t.me/BotFather)에서 봇 생성
2. 봇 토큰 발급 → `.env`의 `TELEGRAM_BOT_TOKEN` 설정
3. 봇과 대화 후 chat_id 확인 → `TELEGRAM_CHAT_ID` 설정

## 🛠️ 서비스 관리 명령어

```bash
# 전체 서비스 시작
docker compose up -d

# 로그 확인
docker compose logs -f backend
docker compose logs -f nginx

# 서비스 재시작
docker compose restart backend

# 서비스 중지
docker compose down

# DB 백업
docker exec aem_postgres pg_dump -U aem_user aem_db > backup_$(date +%Y%m%d).sql
```

## 📊 서비스 포트 현황

| 서비스 | 포트 | 설명 |
|--------|------|------|
| Nginx (웹) | 80, 443 | 프론트엔드 + API 프록시 |
| FastAPI | 8000 | 백엔드 API |
| PostgreSQL | 5432 | 데이터베이스 |
| n8n | 5678 | 워크플로 자동화 |

## 📝 License

MIT License - TheLabBobkim
