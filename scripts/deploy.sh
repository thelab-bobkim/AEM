#!/bin/bash
# ─────────────────────────────────────────────────────────────────────────────
# AEM 경비관리 자동화 시스템 - AWS Lightsail 배포 스크립트
# Ubuntu 22.04 LTS 기준
#
# ★ 사용 포트 (Lightsail 방화벽에 반드시 추가하세요!)
#   8080  - AEM 메인 웹 (프론트엔드 + API)
#   8090  - AEM 백엔드 API
#   5433  - AEM PostgreSQL
#   6380  - AEM Redis
#   5682  - AEM n8n
# ─────────────────────────────────────────────────────────────────────────────

set -e

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 AEM 경비관리 시스템 배포 시작..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# ── 1. Docker 및 Docker Compose 설치 ──────────────────────────
if ! command -v docker &> /dev/null; then
    echo "📦 Docker 설치 중..."
    curl -fsSL https://get.docker.com | sh
    sudo usermod -aG docker $USER
    newgrp docker
    echo "✅ Docker 설치 완료"
else
    echo "✅ Docker 이미 설치됨: $(docker --version)"
fi

# ── 2. 환경변수 파일 확인 ─────────────────────────────────────
if [ ! -f ".env" ]; then
    echo ""
    echo "⚠️  .env 파일이 없습니다."
    cp .env.example .env
    echo "📝 .env.example → .env 복사 완료"
    echo ""
    echo "┌─────────────────────────────────────────┐"
    echo "│  아래 항목을 .env 파일에 반드시 입력하세요   │"
    echo "│  nano .env                              │"
    echo "│                                         │"
    echo "│  POSTGRES_PASSWORD=강력한비밀번호           │"
    echo "│  SECRET_KEY=랜덤32자이상문자열               │"
    echo "│  DAOU_CLIENT_ID=다우오피스클라이언트ID        │"
    echo "│  DAOU_CLIENT_SECRET=다우오피스시크릿          │"
    echo "└─────────────────────────────────────────┘"
    echo ""
    read -p "▶ .env 수정 후 계속하시겠습니까? (y/N): " confirm
    if [[ $confirm != "y" && $confirm != "Y" ]]; then
        echo "배포 취소됨. nano .env 수정 후 다시 실행하세요."
        exit 1
    fi
fi

# ── 3. 필요 디렉토리 생성 ─────────────────────────────────────
mkdir -p backend/uploads logs

# ── 4. SECRET_KEY 자동 생성 (비어있을 경우) ───────────────────
if grep -q "your_very_long_and_random" .env; then
    echo "🔑 SECRET_KEY 자동 생성 중..."
    NEW_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
    sed -i "s|your_very_long_and_random_secret_key_here_change_this|$NEW_KEY|g" .env
    echo "✅ SECRET_KEY 자동 설정 완료"
fi

# ── 5. 서비스 빌드 및 시작 ────────────────────────────────────
echo ""
echo "🔨 Docker 이미지 빌드 중... (처음 실행 시 5~10분 소요)"
docker compose build --no-cache

echo ""
echo "🚀 서비스 시작 중..."
docker compose up -d

# ── 6. 헬스체크 대기 ─────────────────────────────────────────
echo ""
echo "⏳ 서비스 초기화 대기 (30초)..."
sleep 30

# ── 7. 상태 확인 ─────────────────────────────────────────────
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 서비스 상태:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
docker compose ps

SERVER_IP=$(curl -s ifconfig.me 2>/dev/null || hostname -I | awk '{print $1}')

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔗 AEM 접속 URL:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  🌐 메인 웹  : http://$SERVER_IP:8080"
echo "  📖 API 문서 : http://$SERVER_IP:8090/api/docs"
echo "  🤖 n8n     : http://$SERVER_IP:5682"
echo "  🐘 DB      : $SERVER_IP:5433 (aem_db)"
echo ""
echo "⚠️  Lightsail 방화벽에서 아래 포트를 TCP로 추가하세요:"
echo "  8080, 8090, 5433, 6380, 5682"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔑 최초 관리자 계정 생성:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  curl -X POST http://$SERVER_IP:8080/api/v1/auth/init-admin \\"
echo "    -H 'Content-Type: application/json' \\"
echo "    -d '{\"employee_id\":\"admin\",\"name\":\"관리자\",\"password\":\"비밀번호설정\",\"is_admin\":true}'"
echo ""
echo "✅ AEM 배포 완료!"
