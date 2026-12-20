# Changelog

All notable changes to SolarIntelligence will be documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## 2026-12-20

- Security: TLS certificate verification re-enabled for all Waaree API calls; local Flask API binds to 127.0.0.1 with localhost-only CORS; token cache written 0600.
- Data: placeholder analytics removed (fixed health score 92/A+, 0.5%/yr degradation, 230.4 V voltage, peak = 0.65 x capacity). New `history_metrics.py` computes health, capacity factor, estimated performance ratio, uptime and data quality from recorded history.
- Data: daily peak now comes from the hourly profile; zero-yield days without readings are flagged `no_data` (97 days, mostly April to June 2026). Monthly totals now cover the whole history.
- Privacy: plant ID no longer published in `dashboard.json`.
- Hosting: dashboard moves to Cloudflare Pages at solar.bhargav.fyi (`deploy.sh`); the refresh runs on the Mac mini (`ops/`). The Actions cron and GitHub Pages workflows are removed; CI runs only manually or for web-UI commits.
- Docs: README, AGENTS, CLAUDE, SECURITY and Makefile updated (Python 3.10+, 53 tests, correct clone URL).

## [Unreleased]

### Added
- **API Client Exception Resilience:** Wrapped network drops (`requests.exceptions.RequestException`) and malformed JSON responses in `waaree_api_client.py` into structured `WaareeAPIError` exceptions.
- **Resilience Unit Tests:** Added unit tests in `tests/test_api_client.py` asserting proper error translation on network drops, HTTP 503 errors, and invalid server payloads (expanding test suite from 42 to 45 passing tests).
- **Open Source Governance Documentation:** Added comprehensive `CONTRIBUTING.md`, `SECURITY.md`, PR template, and GitHub issue templates.

### Security
- **CI Secret Memory Hardening:** Updated `.github/workflows/solar_update.yml` to inject `WAAREE_CREDENTIALS` directly into pipeline memory via environment variables, eliminating temporary physical credential files on CI runners.
- **CI Minimal Permissions:** Added explicit `permissions: contents: read` to `.github/workflows/ci.yml`.

---

## [5.0.0] - 2026-11-08

### Added
- Standardized Schema v5.0 payload format for `data/dashboard.json`.
- Full mock API client pipeline (`--mock`) enabling complete offline development without Waaree hardware.
- Developer `Makefile` with targets: `test`, `lint`, `demo`, `serve`, `clean`.
- Continuous integration matrix across Python 3.9 through 3.12.
