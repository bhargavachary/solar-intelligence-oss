# Solar Intelligence — Claude Context

Real-time solar monitoring dashboard for a 2.32 kW rooftop PV system (Berhampur, Odisha). Live: https://solar.bhargav.fyi/
Releases: local build + direct Cloudflare upload (`deploy.sh`); refresh runs on the Mac mini. GitHub Actions only for manual or web-UI runs.
Data source: Waaree / FoxESS Cloud API (reverse-engineered REST, no Selenium).

## Architecture
```
waaree_api_client.py   ← core API client (login, plants, devices, generation data)
scraper_api.py         ← Flask HTTP server wrapping the API client (local use)
update_data.py         ← pipeline: fetch → log → CSV → commit → push
update-local.sh        ← shell wrapper for update_data.py (local manual runs)
index.html             ← single-file dashboard (HTML + CSS + JS, no build step)
credentials.json       ← git-ignored — NEVER commit; lives only on the Mac mini
requirements.txt       ← requests>=2.31.0, flask>=3.0.0, flask-cors>=4.0.0
data/
  dashboard.json       ← schema v5.0 — consumed by index.html (do not change top-level keys)
  energy_history.csv   ← daily table with hourly power columns
  energy_logs/         ← immutable daily JSON archives: YYYY-MM-DD.json
docs/
  01-ARCHITECTURE.md
  02-API-REFERENCE.md
  03-SETUP-AND-OPERATIONS.md
.github/workflows/
  ci.yml               ← tests; runs only on manual dispatch or GitHub web-UI commits
history_metrics.py     ← measured analytics (no placeholders)
deploy.sh              ← publish index.html + data/ to Cloudflare Pages (solar.bhargav.fyi)
ops/                   ← Mac mini launchd job (run-update.sh, install-macmini.sh)
```

## Environment
- Python — use `base` conda env (no dedicated env for this project)
  ```bash
  conda activate base
  pip install -r requirements.txt   # if deps not already installed
  ```
- `credentials.json` is git-ignored — create locally from your Waaree account credentials
- The scheduled refresh runs on the Mac mini (launchd, `ops/install-macmini.sh`), not GitHub Actions

## Key Rules
- `dashboard.json` must stay on schema v5.0 — do not add/remove top-level keys without auditing `index.html`
- `energy_logs/` files are immutable write-once archives — never modify existing daily files
- The Mac mini job commits `data/*` and publishes with `deploy.sh` — do not restructure these paths
- `update_data.py --push` does git commit + push — confirm with user before running
- `index.html` is intentionally self-contained (no bundler) — keep it that way

## Common Tasks
```bash
conda activate base
python3 update_data.py           # fetch latest data (no push)
python3 update_data.py --push    # fetch + commit + push (confirm first)
python3 scraper_api.py           # run Flask API server locally
# open index.html in browser to view dashboard
```

## Do Not
- Do not add a build system or npm to this project
- Do not split `index.html` into separate files
- Do not commit `credentials.json` or any API token
- Do not modify files in `energy_logs/` — write-once archives
- Never add placeholder analytics: compute from history or leave the value null
