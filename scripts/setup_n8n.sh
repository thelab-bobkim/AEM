#!/bin/bash
# n8n 카드 내역 동기화 자동화 워크플로 설정
# n8n이 실행 중인 상태에서 실행하세요

echo "n8n 워크플로 설정 스크립트"
echo "n8n 대시보드(http://서버IP:5678)에서 아래 내용을 수동으로 워크플로로 등록하세요:"
echo ""
echo "1. 매일 오전 6시 카드 내역 동기화 (Schedule Trigger + HTTP Request)"
echo "2. 미처리 내역 독려 알림 (매주 월요일 오전 9시)"
echo "3. 결재 상태 동기화 (매시간)"
echo ""
echo "자세한 설정은 docs/n8n-workflows.md 파일을 참고하세요."
