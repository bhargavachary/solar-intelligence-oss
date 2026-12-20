#!/usr/bin/env bash
# Install the scheduled Solar Intelligence refresh on the Mac mini (launchd).
# Runs ops/run-update.sh at 07:00, 10:00, 13:00, 16:00 and 19:00 local time.
#   bash ops/install-macmini.sh            # install / update
#   bash ops/install-macmini.sh --remove   # uninstall
# Needs, once, by hand: credentials.json in the repo root (git-ignored) and `npx wrangler login`.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="fyi.bhargav.solar"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOG="$HOME/Library/Logs/solar-update.log"

if [[ "${1:-}" == "--remove" ]]; then
  launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
  rm -f "$PLIST"; echo "Removed $LABEL"; exit 0
fi

[[ -f "$REPO/credentials.json" ]] || echo "WARNING: $REPO/credentials.json is missing; runs will fail until you add it."
mkdir -p "$(dirname "$PLIST")" "$(dirname "$LOG")"
times=""
for h in 7 10 13 16 19; do
  times+="<dict><key>Hour</key><integer>$h</integer><key>Minute</key><integer>5</integer></dict>"
done
cat > "$PLIST" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>$REPO/ops/run-update.sh</string></array>
  <key>StartCalendarInterval</key><array>$times</array>
  <key>StandardOutPath</key><string>$LOG</string>
  <key>StandardErrorPath</key><string>$LOG</string>
</dict></plist>
P
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "Installed $LABEL -> $PLIST (log: $LOG)"
echo "Test now with: launchctl kickstart -k gui/$(id -u)/$LABEL && tail -f $LOG"
