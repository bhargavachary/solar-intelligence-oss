#!/usr/bin/env bash
# Scheduled refresh, run by launchd on the Mac mini (see ops/install-macmini.sh).
# Fetch -> update data -> commit -> push (private + public) -> publish to Cloudflare.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
PY="${SOLAR_PYTHON:-python3}"
echo "== $(date '+%Y-%m-%d %H:%M:%S %Z') =="
git pull --ff-only origin main
"$PY" update_data.py
git add data/
if git commit -q -m "Data update $(date '+%Y-%m-%d %H:%M') (Mac mini)"; then
  git push -q origin main
  git push -q public main || echo "public push skipped"
fi
bash deploy.sh
