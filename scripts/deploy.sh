#!/usr/bin/env bash
# Botni serverga joylash yoki yangilash.
#   scripts/deploy.sh <server-ip> [foydalanuvchi] [domen]
# Masalan: scripts/deploy.sh 130.61.10.20 ubuntu
# Domen berilmasa, bepul <ip>.sslip.io ishlatiladi.
set -euo pipefail

IP="${1:?Server IP manzilini bering: scripts/deploy.sh <ip> [user] [domen]}"
USER_="${2:-ubuntu}"
DOMAIN="${3:-$IP.sslip.io}"
KEY="${SSH_KEY:-$HOME/.ssh/vocab_bot_deploy}"
DIR="vocab_bot"
SSH=(ssh -i "$KEY" -o StrictHostKeyChecking=accept-new "$USER_@$IP")
cd "$(dirname "$0")/.."

[ -f .env ] || { echo ".env topilmadi"; exit 1; }
echo "==> Server: $USER_@$IP, manzil: https://$DOMAIN"

echo "==> Docker o'rnatilmoqda (kerak bo'lsa) va 80/443 portlar ochilmoqda"
"${SSH[@]}" 'set -e
  if ! command -v docker >/dev/null; then curl -fsSL https://get.docker.com | sudo sh; fi
  sudo usermod -aG docker "$USER" || true
  # Oracle Ubuntu obrazlarida iptables 80/443 ni yopib qo'yadi
  if sudo iptables -L INPUT -n 2>/dev/null | grep -q "REJECT"; then
    for p in 80 443; do sudo iptables -C INPUT -p tcp --dport $p -j ACCEPT 2>/dev/null || sudo iptables -I INPUT 5 -p tcp --dport $p -j ACCEPT; done
    sudo sh -c "command -v netfilter-persistent >/dev/null && netfilter-persistent save" || true
  fi
  mkdir -p ~/'"$DIR"'/storage'

echo "==> Fayllar yuborilmoqda"
rsync -az --delete -e "ssh -i $KEY" \
  --exclude .git --exclude .venv --exclude storage --exclude wordlists \
  --exclude __pycache__ --exclude .pytest_cache --exclude .env \
  ./ "$USER_@$IP:$DIR/"
# .env: tokenni o'zgartirmasdan, faqat Mini App manzilini serverga moslab yuboramiz
grep -v '^WEBAPP_' .env | "${SSH[@]}" "cat > $DIR/.env && printf 'WEBAPP_URL=https://$DOMAIN\n' >> $DIR/.env && chmod 600 $DIR/.env"

if [ "${COPY_DB:-0}" = "1" ] && [ -f storage/bot.db ]; then
  echo "==> Baza ko'chirilmoqda"
  sqlite3 storage/bot.db ".backup '/tmp/vocab_bot_upload.db'"
  rsync -az -e "ssh -i $KEY" /tmp/vocab_bot_upload.db "$USER_@$IP:$DIR/storage/bot.db"
  rm -f /tmp/vocab_bot_upload.db
fi

echo "==> Ishga tushirilmoqda"
"${SSH[@]}" "cd $DIR && sudo DOMAIN=$DOMAIN docker compose -f docker-compose.prod.yml up -d --build && sleep 5 && sudo docker compose -f docker-compose.prod.yml logs --tail 20 bot"

echo "==> Tayyor: https://$DOMAIN"
