#!/usr/bin/env bash
# Scheduled refresh, run by launchd on the Mac mini (see ops/install-macmini.sh).
# Fetch -> update data -> commit -> push (private + public) -> publish to Cloudflare.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="/opt/local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if [[ -n "${SOLAR_PYTHON:-}" ]]; then
  PY="$SOLAR_PYTHON"
elif [[ -x ".venv/bin/python3" ]]; then
  PY=".venv/bin/python3"
else
  PY="python3"
fi
echo "== $(date '+%Y-%m-%d %H:%M:%S %Z') =="
git pull --ff-only origin main
"$PY" update_data.py
git add data/
if git commit -q -m "Data update $(date '+%Y-%m-%d %H:%M') (Mac mini)"; then
  git push -q origin main
  git push -q public main || echo "public push skipped"
fi
bash deploy.sh
