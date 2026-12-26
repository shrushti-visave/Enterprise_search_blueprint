# Operations Runbook

## Local Development

```powershell
$env:JWT_SECRET = python -c "import secrets; print(secrets.token_urlsafe(48))"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The local API is intentionally bound to loopback. `GET /live` checks process liveness, `GET /ready` checks PostgreSQL, and `GET /metrics` exposes aggregate Prometheus data.

## Container Deployment

Docker is not available on the current development machine, so these steps are unverified here. Set all secrets in `.env`, including a random `JWT_SECRET` of at least 32 characters and an LLM API key if answers are enabled.

```powershell
docker compose config
docker compose up -d --build
docker compose ps
docker compose logs --tail 100 api
docker compose --profile observability up -d
docker compose down
```

Prometheus and Grafana bind to localhost on ports 9090 and 3000. Import the provisioned dashboard if Grafana does not load it automatically.

## Common Failures

- **401 from API:** JWT absent, expired, wrong signature, or issuer/audience mismatch.
- **503 authentication not configured:** `JWT_SECRET` is unset or shorter than 32 characters.
- **503 from answer endpoint:** provider key missing, provider unreachable, timeout, or invalid provider response.
- **403 ingestion:** caller clearance is below the document classification.
- **No search results:** check tenant, role/department/owner scope and classification clearance before suspecting ranking.
- **Dense model load failure:** check internet access and `.cache/huggingface` write permissions; files are cached under the configured D: workspace path locally.
- **`/ready` returns 503:** PostgreSQL is unreachable. The local retrieval prototype can still search in memory, but readiness correctly reports the database dependency as unavailable.

## Current Operational Limitations

Documents and indexes are process-local, restart loses the corpus, and no durable ingestion queue or delete-convergence worker is running. Do not treat this service as production-ready. Backups, retention, key rotation, TLS, alert thresholds, load tests and incident drills remain to be implemented/verified.
