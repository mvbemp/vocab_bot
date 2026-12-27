#!/bin/bash
# Botni shu kompyuterda doimiy ishlatish: HTTPS tunnel + bot, uyquga ketmaslik.
# launchd (deploy/uz.vocabbot.plist) orqali ishga tushadi va to'xtasa qayta yonadi.
cd "$(dirname "$0")/.."
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
mkdir -p storage
LOG=storage/tunnel.log

cleanup() { kill "$TUN" "$BOT" 2>/dev/null; wait 2>/dev/null; }
trap cleanup EXIT INT TERM

: > "$LOG"
cloudflared tunnel --no-autoupdate --url http://127.0.0.1:8080 >>"$LOG" 2>&1 &
TUN=$!
URL=""
for _ in $(seq 1 45); do
  URL=$(grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' "$LOG" | head -1)
  [ -n "$URL" ] && break
  sleep 1
done
if [ -n "$URL" ]; then
  echo "$(date '+%F %T') Tunnel: $URL"
  export WEBAPP_URL="$URL"   # .env dagidan ustun turadi
else
  echo "$(date '+%F %T') Tunnel ochilmadi — bot Mini App'siz ishga tushadi"
fi

# caffeinate: bot ishlayotganda kompyuter uyquga ketmaydi
caffeinate -i -s .venv/bin/python -m app.main &
BOT=$!

# Ikkalasidan biri to'xtasa — chiqamiz, launchd hammasini qayta ishga tushiradi
while kill -0 "$BOT" 2>/dev/null && { [ -z "$URL" ] || kill -0 "$TUN" 2>/dev/null; }; do
  sleep 15
done
echo "$(date '+%F %T') Jarayon to'xtadi, qayta ishga tushiriladi"
exit 1
