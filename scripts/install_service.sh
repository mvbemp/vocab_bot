#!/bin/bash
# Botni macOS xizmati sifatida o'rnatadi: kompyuter yoqilganda o'zi ishga tushadi.
#   scripts/install_service.sh          — o'rnatish / qayta ishga tushirish
#   scripts/install_service.sh remove   — o'chirish
set -e
cd "$(dirname "$0")/.."
DIR="$PWD"; LABEL=uz.vocabbot
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
# bootout asinxron: xizmat to'liq to'xtaguncha kutamiz (aks holda bootstrap "I/O error" beradi)
for _ in $(seq 1 30); do launchctl print "gui/$(id -u)/$LABEL" >/dev/null 2>&1 || break; sleep 0.5; done
if [ "$1" = "remove" ]; then rm -f "$PLIST"; echo "Xizmat o'chirildi."; exit 0; fi
mkdir -p "$HOME/Library/LaunchAgents" storage
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>$DIR/scripts/run_local.sh</string></array>
  <key>WorkingDirectory</key><string>$DIR</string>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>20</integer>
  <key>StandardOutPath</key><string>$DIR/storage/bot.log</string>
  <key>StandardErrorPath</key><string>$DIR/storage/bot.log</string>
</dict>
</plist>
PL
plutil -lint "$PLIST" >/dev/null
for i in 1 2 3; do
  launchctl bootstrap "gui/$(id -u)" "$PLIST" 2>/dev/null && break
  [ $i = 3 ] && { echo "Xizmatni ishga tushirib bo'lmadi"; exit 1; }
  sleep 2
done
echo "Xizmat ishga tushdi. Log: $DIR/storage/bot.log"
