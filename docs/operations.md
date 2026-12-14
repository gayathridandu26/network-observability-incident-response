# Operations runbook

## Deployment
1. Install Python 3.12 and Docker Compose. Run `python setup_env.py` once. Keep `.env` private and do not share token values.
2. Run `docker compose up --build -d`; API is bound to localhost:8001. Open `http://localhost:8001/docs` and authorize as the operator or reviewer using the corresponding token from `.env`.
3. Check `/health/ready`; run `docker compose logs api` to investigate service failures. To enable the optional local Prometheus instance, use `docker compose --profile monitoring up -d` and inspect its Targets and Alerts pages.
4. `docker compose down` stops services without deleting the named volume. Do not use `down -v` unless intentionally deleting all lab state.

## Incident procedure
- Check service readiness, database free space, and the latest report; inspect structured status logs and audit records. Distinguish missing or invalid evidence from a network outage.
- Stop the API before taking a consistent SQLite file backup (including any WAL files). Restore only while stopped and validate on a disposable copy before restarting. Restore drills are not yet tested.
- Rotate both tokens on exposure, restart the API, and review logs. Tokens represent roles rather than individual identities. No public internet exposure is supported.
- Alerts are local Prometheus rules; external notification delivery and Grafana are not implemented.

## Deployment boundaries
Single-node SQLite lab only; no HA, SSO, TLS termination, tenant isolation, production secrets vault, or external alert routing. A production rollout needs identity-based authorization, TLS, database migrations, centralized logs, retention and backup/restore testing, capacity validation, and independent security review. Docker and Prometheus configuration are supplied but have not been executed in the authoring environment.
