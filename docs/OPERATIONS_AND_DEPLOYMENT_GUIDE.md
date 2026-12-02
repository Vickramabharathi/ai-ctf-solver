# Production Operations, Security & Deployment Guide

## 1. System Architecture & Services

The platform deploys via [docker-compose.yml](file:///c:/Users/HP/OneDrive/Desktop/projects/CTF%20Solver/docker-compose.yml) or Kubernetes manifests ([k8s/deployment.yaml](file:///c:/Users/HP/OneDrive/Desktop/projects/CTF%20Solver/k8s/deployment.yaml)):

| Service | Purpose | Container / Port |
|---|---|---|
| `nginx` | TLS-ready reverse proxy, security headers, SPA & API routing | `nginx:1.27-alpine` (`80`, `443`) |
| `frontend` | React 18 + Tailwind v4 SPA built via Vite 6 | `docker/Dockerfile.frontend` (internal `80`) |
| `backend` | FastAPI + LangGraph orchestration API + `/metrics` | `docker/Dockerfile.backend` (internal `8000`) |
| `postgres` | Primary transactional store (Alembic migrations `001`–`010`) | `postgres:16-alpine` (`5432`) |
| `redis` | Caching & session broker | `redis:7-alpine` (`6379`) |
| `chromadb` | Semantic vector store for RAG collections | `chromadb/chroma:0.5.20` (`8001`->`8000`) |
| `prometheus` | Metrics scraper polling `backend:8000/metrics` every 15s | `prom/prometheus:v2.55.1` (`9090`) |
| `grafana` | Pre-provisioned monitoring dashboards | `grafana/grafana:11.3.0` (`3001`->`3000`) |
| `ollama` *(optional)* | Local open-weights LLM inference (`--profile local-llm`) | `ollama/ollama:latest` (`11434`) |

---

## 2. Production Deployment Guide

### 2.1 Docker Compose Deployment
```bash
# 1. Configure environment secrets
cp .env.example .env
# Edit .env: set a 64-byte random SECRET_KEY, strong POSTGRES_PASSWORD, and LLM keys.

# 2. Build hardened security tool sandbox image (for Phase 6/10 Docker execution)
docker build -f docker/Dockerfile.tools -t ctf-tools-sandbox:latest .

# 3. Build and launch the complete production stack
docker compose up -d --build

# Optional: include local Ollama inference
docker compose --profile local-llm up -d --build

# 4. Verify container health and endpoints
docker compose ps
curl -fsS http://localhost/health
curl -fsS http://localhost/metrics
```

### 2.2 Kubernetes Deployment
```bash
kubectl apply -f k8s/deployment.yaml
kubectl -n ctf-solver get pods,svc,hpa,ingress
```

---

## 3. Monitoring & Centralized Logging Guide

- **Prometheus Scrape Target:** `http://localhost:9090` scraping `/metrics` (`ctf_http_requests_total`, `ctf_http_request_duration_ms_avg`, `ctf_db_connected`, `ctf_db_latency_ms`, `ctf_memory_records_total`, `ctf_rag_retrievals_total`, `ctf_tool_executions_total`, `ctf_solved_challenges_verified_total`, `ctf_coaching_sessions_total`, `ctf_llm_requests_total`, `ctf_llm_tokens_total`).
- **Grafana Dashboard:** Open `http://localhost:3001` (default credentials configured via `GRAFANA_USER`/`GRAFANA_PASSWORD`). The dashboard [ctf_solver_overview.json](file:///c:/Users/HP/OneDrive/Desktop/projects/CTF%20Solver/docker/grafana/dashboards/ctf_solver_overview.json) auto-provisions under folder `CTF Solver`.
- **Structured JSON Logs:** When `APP_ENV=production`, `structlog` outputs JSON lines carrying `timestamp`, `level`, `logger`, `event`, `request_id`, and `correlation_id` headers (`X-Request-ID`, `X-Correlation-ID`) alongside DB `AuditLog` entries.

---

## 4. Load Testing Guide (50 – 1,000 Users)

### Option A — Locust (`backend/tests/locustfile.py`)
```bash
cd backend
locust -f tests/locustfile.py --host http://localhost -u 50   -r 10 --headless -t 30s --csv=perf_50
locust -f tests/locustfile.py --host http://localhost -u 100  -r 20 --headless -t 30s --csv=perf_100
locust -f tests/locustfile.py --host http://localhost -u 250  -r 25 --headless -t 60s --csv=perf_250
locust -f tests/locustfile.py --host http://localhost -u 500  -r 50 --headless -t 60s --csv=perf_500
locust -f tests/locustfile.py --host http://localhost -u 1000 -r 50 --headless -t 60s --csv=perf_1000
```

### Option B — k6 (`scripts/k6_load_test.js`)
```bash
k6 run -e BASE_URL=http://localhost scripts/k6_load_test.js
```

---

## 5. Backup & Disaster Recovery

### Automated Backup
- **Linux/macOS (`scripts/backup.sh`):** Dumps `postgres` (`pg_dump | gzip`), archives `chroma_data` + `workspaces`, snapshots `.env` (`chmod 600`), and generates `SHA256SUMS`.
- **Windows (`scripts/backup.ps1`):** Runs `pg_dump` or copies dev SQLite DB, compresses `chroma_data` + `workspaces`, and copies `.env`.

### Disaster Recovery Procedure
```bash
# Verify SHA-256 checksums, restore PostgreSQL, and extract ChromaDB + Workspaces:
bash scripts/restore.sh ./backups/<TIMESTAMP>
docker compose restart backend
```

---

## 6. OWASP API & DevSecOps Security Checklist

| Security Control | Implementation Reference | Status |
|---|---|---|
| **Broken Object/Function Auth (OWASP API1/API5)** | JWT `get_current_active_user` + RBAC `RoleChecker` on admin/student routes | Verified (`test_users.py`, `test_coach_api.py`) |
| **Unsafe Consumption / Shell Injection (API8)** | Strict `ToolValidationService` + `SecurityValidator` allowlists; zero raw shell execution | Verified (`test_tool_security_validator.py`) |
| **Path Traversal / Zip Bombs (CWE-22)** | Canonical workspace resolution + uncompressed size/count guards | Verified (`test_archive_security.py`) |
| **Prompt Injection & CoT Exposure (LLM01/LLM06)** | `PromptSecurityGuard.sanitize_text` + `MemorySecurityService.strip_or_reject_cot` + Fernet metadata | Verified (`test_production_readiness.py`) |
| **Rate Limiting & HTTP Security Headers** | Sliding-window `RateLimitMiddleware` + Nginx `HSTS`, `nosniff`, `DENY`, `server_tokens off` | Verified (`test_health.py`, `nginx.conf`) |
| **Non-Root Container Hardening** | Dedicated `appuser` (UID 1000) in backend container & `ctfuser` in tools sandbox | Configured (`Dockerfile.backend`, `Dockerfile.tools`) |
| **CI Security Gates** | Ruff lint, `pip-audit`, `pip-licenses`, `npm audit`, `Gitleaks`, Trivy image scan | Configured (`.github/workflows/ci-cd.yml`) |

---

## 7. Developer, Admin, User & Troubleshooting Guides

- **Developer Workflow:** Edit backend code under `backend/app/`, add migrations via `alembic revision`, verify with `ruff check .` and `python -m pytest tests/ -v`, rebuild frontend via `cd frontend && npm run build`. Swagger/OpenAPI docs auto-serve at `/docs` when `DEBUG=true`.
- **Administrator Tasks:** Rotate `SECRET_KEY` and `POSTGRES_PASSWORD`, schedule daily cron execution of `scripts/backup.sh`, monitor Grafana `/metrics` alerts, prune stale memories via `/api/v1/memory/cleanup`.
- **User Manual:**
  1. Register/Login (`/api/v1/auth/login`) and paste JWT token in Frontend header bar.
  2. Create a Challenge & upload binary/PCAP/web artifacts; inspect Phase 4–8 results across tabs.
  3. Open **Autonomous Solver** to execute end-to-end LangGraph solving and download Markdown/HTML/PDF write-ups.
  4. Open **AI Coach & Learning** to chat in Beginner/Intermediate/Expert modes, inspect the 8-domain SVG Skill Radar, review adaptive recommendations, and export PDF/HTML progress reports.
- **Troubleshooting:**
  - *429 Too Many Requests under synthetic tests:* Ensure `RATE_LIMIT_REQUESTS_PER_MINUTE` matches expected burst concurrency.
  - *Docker sandbox offline:* Platform degrades cleanly to hermetic safe fallback for inspection tools (`file`, `strings`) while marking external binaries `BLOCKED` or unavailable until Docker daemon is started.

---

## 8. Release Notes (v1.0.0 — Complete Platform Release)
- Integrated Phases 1–12 cleanly: FastAPI Clean Architecture core, Workspace & Archive Defense, Static Intelligence Plugins, Explainable SOC Classifier, Dockerized Tool Sandbox, 8 Specialist Agents + Judge, Bounded Self-Correction, Self-Learning ChromaDB RAG, Autonomous 6-node Solver & Flag Verifier, AI Coach + 8-Domain Learning Analytics, Prometheus/Grafana Monitoring, CI/CD, and Academic Evaluation Suite.
