#!/usr/bin/env bash
# Publish the dashboard to Cloudflare Pages (solar.bhargav.fyi).
# Ships only what the browser needs: index.html and data/.
#   bash deploy.sh
set -euo pipefail
cd "$(dirname "$0")"
PROJECT="${SOLAR_PAGES_PROJECT:-bhargavsolar}"
dist="$(mktemp -d)"
trap 'rm -rf "$dist"' EXIT
cp index.html "$dist/"
mkdir -p "$dist/data"
cp data/dashboard.json data/energy_history.csv "$dist/data/"
cp -R data/energy_logs "$dist/data/"
cat > "$dist/_headers" <<'H'
/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: DENY
/data/*
  Cache-Control: public, max-age=300
H
npx --yes wrangler pages deploy "$dist" --project-name "$PROJECT" --branch main --commit-dirty=true \
  || { echo "retrying upload once..."; sleep 5; npx --yes wrangler pages deploy "$dist" --project-name "$PROJECT" --branch main --commit-dirty=true; }
