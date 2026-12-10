#!/bin/sh
# Supabase 무료 요금제는 자동 백업이 없어 내 컴퓨터로 DB를 내려받는다.
# DB 접속 주소는 저장소 밖 ~/.portfolio_db_url 파일 한 줄에 둔다(커밋되지 않도록).
set -e
URL_FILE="$HOME/.portfolio_db_url"
[ -s "$URL_FILE" ] || { echo "$URL_FILE 파일에 Supabase DB 접속 주소를 넣어 주세요."; exit 1; }
mkdir -p "$HOME/portfolio-backups"
OUT="$HOME/portfolio-backups/portfolio_$(date +%Y%m%d_%H%M).sql"
/opt/homebrew/opt/libpq/bin/pg_dump "$(cat "$URL_FILE")" --no-owner --no-privileges -f "$OUT"
echo "백업 완료: $OUT"
