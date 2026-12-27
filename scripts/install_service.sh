#!/bin/bash
# Botni macOS xizmati sifatida o'rnatadi: kompyuter yoqilganda o'zi ishga tushadi.
#   scripts/install_service.sh          — o'rnatish / qayta ishga tushirish
#   scripts/install_service.sh remove   — o'chirish
set -e
cd "$(dirname "$0")/.."
DIR="$PWD"; LABEL=uz.vocabbot
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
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
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "Xizmat ishga tushdi. Log: $DIR/storage/bot.log"
