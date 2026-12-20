# 03 — Setup & Operations Guide

## Prerequisites

- Python 3.10+ with `pip`
- Git

## Installation

```bash
git clone https://github.com/bhargavachary/solar-intelligence.git
cd solar-intelligence

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuration

Create `credentials.json` in the project root:

```json
{
    "username": "<waaree_portal_username>",
    "password": "<waaree_portal_password>",
    "plant_id": "<station_id_from_api>",
    "plant_capacity_kw": 2.32,
    "location": "Berhampur, Odisha"
}
```

## Usage

### One-Command Update (Fetch + Commit + Push)

```bash
./update-local.sh
```

### CLI Data Access

```bash
# Fetch latest data (no push)
python3 update_data.py

# Fetch + commit + push the source (publish separately with: bash deploy.sh)
python3 update_data.py --push

# Raw API client commands
python3 waaree_api_client.py --dashboard      # Live summary
python3 waaree_api_client.py --hourly          # Hourly generation
python3 waaree_api_client.py --monthly         # Monthly breakdown
python3 waaree_api_client.py --dashboard --json # JSON output
```

### Local API Server

```bash
python3 scraper_api.py
# Listens on http://localhost:8006
```

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/trigger_scrape` | POST/GET | Refresh dashboard data (async) |
| `/status` | GET | Last update status |
| `/health` | GET | Health check |
| `/api/live` | GET | Live power + yield |
| `/api/hourly` | GET | Today's hourly generation |
| `/api/daily` | GET | This month's daily generation |
| `/api/monthly` | GET | This year's monthly generation |
| `/api/dashboard` | GET | Full dashboard payload |

### Local Dashboard

```bash
python3 -m http.server 8080
# Open http://localhost:8080
```

## Automated Updates (Mac mini, launchd)

The refresh runs on the always-on Mac mini, not on GitHub Actions:

```bash
# once, by hand: credentials.json in the repo root, and `npx wrangler login`
bash ops/install-macmini.sh            # installs fyi.bhargav.solar (07:05, 10:05, 13:05, 16:05, 19:05)
launchctl kickstart -k gui/$(id -u)/fyi.bhargav.solar   # run now
tail -f ~/Library/Logs/solar-update.log
bash ops/install-macmini.sh --remove   # uninstall
```

Each run: `git pull` -> `update_data.py` -> commit `data/` -> push to `origin` and `public` -> `deploy.sh` (Cloudflare Pages project `bhargavsolar`, custom domain solar.bhargav.fyi).

## Data Schema (v5.0)

The dashboard reads `data/dashboard.json` with this structure:

```
{
  "meta":           { schema_version, capacity, location, data_source, log_count, date_range }
  "summary":        { peak_power, avg_power, latest_timestamp, daily/monthly/total yield }
  "live":           { timestamp, power_kw, daily/monthly/total yield, status }
  "last_7_days":    [ { date, yield_kwh, peak_power, avg_power, record_count } ]
  "today_records":  [ { timestamp, power, yield, status, extraction_method } ]
  "monthly":        { "month_year": { yield, days_active, days_no_data, peak_power } }
  "analytics":      { health, statistics, daily_progress, power_trend, production_monitoring, anomalies, seasonal_forecast }  (computed in history_metrics.py)
}
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Login fails (errno 41809) | Signature error — check `waaree_api_client.py` signature code |
| Login fails (406) | Must use `data=json.dumps()` not `json=` in requests |
| Empty plant list | Use `pageSize: 10` (API bug with larger values) |
| Token expired (41808) | Delete `.waaree_token.json`, re-run |
| Dashboard blank | Check `data/dashboard.json` exists and is valid JSON |
| API quota exceeded | Wait until midnight IST (1440 calls/day) |
