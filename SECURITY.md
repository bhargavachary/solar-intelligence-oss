# Security Policy

SolarIntelligence processes solar generation telemetry and interacts with the Waaree / FoxESS Cloud REST API. The security of credential handling and data storage is taken seriously.

---

## Supported Versions

| Version | Supported |
|---|---|
| `main` (Schema v5.0) | Yes |
| < Schema v5.0 | No |

---

## Credential Safety & Boundaries

1. **No Credentials in Version Control:**
   - `credentials.json`, `.waaree_token.json`, and all token caches are strictly `.gitignore`d.
   - The scheduled refresh runs on the owner's Mac mini; GitHub Actions holds no credentials. 

2. **Read-Only Telemetry:**
   - SolarIntelligence interacts exclusively with read-only telemetry endpoints (`/c/v0/device/list`, `/generic/v0/plant/history/report`). It does not send write or control commands to inverter hardware or grid interconnects.

3. **Transport and local surfaces:**
   - All Waaree API calls verify TLS certificates (verification was previously disabled; fixed 20 Dec 2026).
   - The optional local Flask API binds to `127.0.0.1` by default and allows only localhost origins.
   - The cached session token is written with `0600` permissions.
   - Credentials live only on the Mac mini that runs the scheduled refresh; no CI secrets are needed.

4. **Atomic File Operations:**
   - All output file writes (`dashboard.json`, `energy_history.csv`, and daily energy logs) use atomic temporary file replacement (`os.replace`) to prevent corrupted states on process interruption.

---

## Reporting a Security Vulnerability

If you identify a security issue, sensitive credential exposure, or insecure API interaction:
- Please report it responsibly via email to **`contact@bhargavachary.com`** or via the contact form at [`https://bhargav.work/contact/`](https://bhargav.work/contact/).
- Do not open a public GitHub issue for sensitive security or credential vulnerabilities.
- We acknowledge security reports within 48 hours and work with you to coordinate a timely resolution.
