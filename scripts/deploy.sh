#!/bin/bash
# ─────────────────────────────────────────────────────────────
# AEM 경비관리 자동화 시스템 - AWS Lightsail 배포 스크립트
# Ubuntu 22.04 LTS 기준
# ─────────────────────────────────────────────────────────────

set -e

echo "🚀 AEM 경비관리 시스템 배포 시작..."

# ── 1. Docker 및 Docker Compose 설치 ────────────────────────
if ! command -v docker &> /dev/null; then
    echo "📦 Docker 설치 중..."
    curl -fsSL https://get.docker.com | sh
    sudo usermod -aG docker $USER
    echo "✅ Docker 설치 완료"
fi

if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "📦 Docker Compose 설치 중..."
    sudo apt-get update && sudo apt-get install -y docker-compose-plugin
fi

# ── 2. 환경 변수 파일 확인 ────────────────────────────────────
if [ ! -f ".env" ]; then
    echo "⚠️  .env 파일이 없습니다. .env.example을 복사합니다..."
    cp .env.example .env
    echo "📝 .env 파일을 열어 실제 값을 입력하세요!"
    echo "   nano .env"
    echo ""
    echo "최소 필수 항목:"
    echo "  - POSTGRES_PASSWORD"
    echo "  - SECRET_KEY"
    echo "  - DAOU_CLIENT_ID"
    echo "  - DAOU_CLIENT_SECRET"
    echo ""
    read -p "계속하시겠습니까? (y/N): " confirm
    if [[ $confirm != "y" && $confirm != "Y" ]]; then
        exit 1
    fi
fi

# ── 3. 필요 디렉토리 생성 ─────────────────────────────────────
mkdir -p nginx/ssl
mkdir -p backend/uploads

# ── 4. 서비스 빌드 및 시작 ────────────────────────────────────
echo "🔨 Docker 이미지 빌드 중..."
docker compose build --no-cache

echo "🚀 서비스 시작 중..."
docker compose up -d

# ── 5. 상태 확인 ────────────────────────────────────────────
echo "⏳ 서비스 준비 대기 중 (30초)..."
sleep 30

echo ""
echo "📊 서비스 상태:"
docker compose ps

echo ""
echo "🔗 접속 URL:"
echo "  프론트엔드: http://$(hostname -I | awk '{print $1}')"
echo "  백엔드 API: http://$(hostname -I | awk '{print $1}')/api/docs"
echo "  n8n: http://$(hostname -I | awk '{print $1}'):5678"

echo ""
echo "✅ 배포 완료!"
echo ""
echo "🔑 최초 관리자 계정 생성:"
echo "  curl -X POST http://localhost/api/v1/auth/init-admin \\"
echo "    -H 'Content-Type: application/json' \\"
echo "    -d '{\"employee_id\":\"admin\",\"name\":\"관리자\",\"password\":\"your_password\",\"is_admin\":true}'"
