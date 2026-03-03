# AEM - 다우오피스 경비관리 자동화 시스템

[![Python](https://img.shields.io/badge/Python-3.11-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110-green)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61dafb)](https://reactjs.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791)](https://postgresql.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ed)](https://docker.com)

## 📌 시스템 개요

AWS Lightsail 기반의 **다우오피스 경비관리 자동화 시스템**입니다.

- ✅ 개인카드 / 법인카드 병행 처리
- ✅ Google Vision API OCR로 영수증 자동 인식
- ✅ 다우오피스 OpenAPI 연동 자동 결재 상신
- ✅ 배치 상신 (API 호출 월 600회 제한 대응)
- ✅ n8n 워크플로 자동화 (카드 내역 동기화, 독려 알림)
- ✅ PWA (모바일 앱처럼 설치 가능)

---

## 🔌 AEM 전용 포트 (기존 서비스와 완전 분리)

> AWS Lightsail 방화벽에 아래 포트를 **TCP**로 추가해야 합니다.

| 포트 | 서비스 | 설명 |
|------|--------|------|
| **8080** | AEM 메인 웹 | Nginx 리버스 프록시 (프론트엔드 + API 통합) |
| **8090** | AEM 백엔드 API | FastAPI 직접 접근 / Swagger UI |
| **5433** | AEM PostgreSQL | 전용 DB (기존 5432와 분리) |
| **6380** | AEM Redis | 캐시/작업 큐 |
| **5682** | AEM n8n | 워크플로 자동화 (기존 5678/5679와 분리) |

### Lightsail 방화벽에 포트 추가하는 방법
1. AWS Lightsail 콘솔 → 해당 인스턴스 클릭
2. **네트워킹** 탭 → **IPv4 방화벽** → **규칙 추가**
3. 아래 5개 포트를 각각 TCP로 추가:
   - `8080` (AEM 웹)
   - `8090` (AEM API)
   - `5433` (AEM DB)
   - `6380` (AEM Redis)
   - `5682` (AEM n8n)

---

## 🗂️ 프로젝트 구조

```
AEM/
├── backend/                # FastAPI 백엔드
│   ├── app/
│   │   ├── models/         # DB 모델 (Card, Transaction, Employee ...)
│   │   ├── schemas/        # Pydantic 스키마
│   │   ├── routers/        # API 라우터 (cards, transactions, auth ...)
│   │   ├── services/       # 비즈니스 로직 (Daou, OCR, Notification)
│   │   └── utils/          # JWT 인증, 이미지 압축
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/               # React PWA
│   ├── src/
│   │   ├── pages/          # 로그인/대시보드/거래내역/영수증등록/카드관리/관리자
│   │   ├── components/     # Layout, CameraCapture, StatusBadge
│   │   ├── services/       # API 클라이언트 (axios)
│   │   └── store/          # Zustand 전역상태
│   └── Dockerfile
├── nginx/                  # Nginx 리버스 프록시 설정
├── scripts/                # 자동 배포 스크립트
├── docker-compose.yml      # 전체 서비스 오케스트레이션 (★포트 설정 포함)
└── .env.example            # 환경변수 템플릿
```

---

## 🚀 AWS 서버 배포 방법 (43.203.181.195)

### Step 1. Lightsail 방화벽 포트 추가
> Lightsail 콘솔에서 아래 5개 포트를 TCP로 먼저 추가하세요.
> `8080`, `8090`, `5433`, `6380`, `5682`

### Step 2. SSH 접속 및 저장소 클론
```bash
ssh ubuntu@43.203.181.195

git clone https://github.com/thelab-bobkim/AEM.git
cd AEM
```

### Step 3. 환경변수 설정
```bash
cp .env.example .env
nano .env
```

**필수 설정 항목:**
```env
POSTGRES_PASSWORD=강력한비밀번호
SECRET_KEY=랜덤32자이상문자열
DAOU_CLIENT_ID=다우오피스_클라이언트_ID
DAOU_CLIENT_SECRET=다우오피스_클라이언트_시크릿
DAOU_CALLBACK_URL=http://43.203.181.195:8080/api/v1/callbacks/daou
```

### Step 4. 배포 실행
```bash
chmod +x scripts/deploy.sh
./scripts/deploy.sh
```

### Step 5. 최초 관리자 계정 생성
```bash
curl -X POST http://43.203.181.195:8080/api/v1/auth/init-admin \
  -H "Content-Type: application/json" \
  -d '{"employee_id":"admin","name":"관리자","password":"비밀번호","is_admin":true}'
```

---

## 🔌 API 주요 엔드포인트

접속: `http://43.203.181.195:8080/api/docs` (Swagger UI)

| 분류 | 엔드포인트 | 설명 |
|------|-----------|------|
| 인증 | `POST /api/v1/auth/login` | 로그인 |
| 인증 | `POST /api/v1/auth/init-admin` | 최초 관리자 생성 |
| 카드 | `GET /api/v1/cards/` | 카드 목록 |
| 카드 | `POST /api/v1/cards/` | 카드 등록 |
| 거래 | `GET /api/v1/transactions/` | 내역 조회 |
| 거래 | `POST /api/v1/transactions/{id}/upload-receipt` | 영수증 업로드 + OCR |
| 거래 | `POST /api/v1/transactions/submit/single/{id}` | 단건 결재 상신 |
| 거래 | `POST /api/v1/transactions/submit/batch` | 배치 결재 상신 |
| 콜백 | `POST /api/v1/callbacks/daou` | 결재 승인/반려 웹훅 |
| 관리자 | `GET /api/v1/admin/summary` | 경비 요약 |
| 관리자 | `POST /api/v1/admin/send-reminder` | 독려 알림 발송 |

---

## 🛠️ 서비스 관리 명령어

```bash
# 서비스 상태 확인
docker compose ps

# 로그 확인
docker compose logs -f backend     # 백엔드 로그
docker compose logs -f nginx       # Nginx 로그

# 서비스 재시작
docker compose restart backend

# 전체 중지
docker compose down

# 업데이트 배포 (git pull 후)
git pull origin main
docker compose up -d --build

# DB 백업
docker exec aem_postgres pg_dump -U aem_user aem_db > backup_$(date +%Y%m%d).sql
```

---

## ⚙️ 다우오피스 설정 가이드

### 결재양식 코드 (formCode)
- `EXPENSE_PERSONAL` → 개인카드 경비처리 양식
- `EXPENSE_CORPORATE` → 법인카드 경비처리 양식

> 실제 다우오피스 관리자 페이지에서 결재양식 코드 확인 후 `AccountMapping` 테이블에 등록

### API 호출 제한 관리 (월 600회)
- **배치 상신** 기능 사용 권장: 여러 건을 하나의 결재문서로 묶어 상신
- `POST /api/v1/transactions/submit/batch` - 여러 건 선택 후 한 번에 상신

---

## 📝 License

MIT License - TheLabBobkim
