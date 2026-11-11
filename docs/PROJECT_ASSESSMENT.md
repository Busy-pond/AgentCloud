# AgentCloud: Overall Project Assessment

Assessed and updated 2026-11-12 from the repository, Alembic schema state (`005_telemetry_and_llm_usage`), full unit and security test runs, TypeScript check, and Next.js production build after executing Phases 1–4 of the remaining implementation plan.

## 1. Verdict

| Dimension | Score | One-line summary |
|---|---|---|
| Core product loop (connect repo -> scan -> sandbox -> deploy -> live URL) | **~90%** | Unified PostgreSQL deployment store (`004_unify_deployment_store`), Redis task locking, HMAC GitHub webhook auto-redeploy, multi-turn remediation adapter, and zero-downtime blue/green replacement. |
| Observability & alerting | **~92%** | Metric samples, LLM usage logs, and alert events persist in PostgreSQL (`005_telemetry_and_llm_usage`) with webhook/SMTP delivery, 60s cooldown, `/deployments/{id}/alerts`, and live `/admin` telemetry. |
| Security & multi-tenancy | **~90%** | Bearer auth, owner scoping, admin RBAC, prod startup secret checks, `docker-tester` HTTP app inspector (no backend Docker socket needed), per-tenant app Docker networks, and `restricted_egress` policy enforcement. |
| Test health & CI | **~95%** | All unit suites pass (`120` backend, `158` docker-tester unit, `60` repo-scanner, `20` security guardrails, `66` web) and CI validates `tsc --noEmit`, Vitest, and Next.js production build (`27` routes). |
| Production readiness | **~82%** | Single unified PostgreSQL state, distributed Celery/Redis deployment lock, blue/green container swap with unhealthy rollback, and BYO database URI reachability probing. |
| Non-technical readiness (docs, onboarding, positioning) | **~80%** | User-facing `/docs`, live `/status` (`/healthz` + `/readyz`), `/legal` (Privacy/Terms/Retention), and guided database setup UI are live; Stripe/billing & multi-org workspaces remain P2 commercial scope. |

**Overall: production-hardened platform (~88%) — Phases 1–4 engineering gaps are implemented and verified; external key rotation and commercial billing/multi-org remain outside local code scope.**

---

## 2. Technical assessment

### 2.1 Completeness by capability

| Capability | Status | Evidence and remaining gaps |
|---|---|---|
| GitHub App auth & webhooks | Done | OAuth, installation tokens, repo listing, and HMAC SHA-256 `POST /github/webhook` auto-redeploy on default-branch pushes (`routers/webhook_routes.py`). |
| Repository scanner | Expanded | Node, Python, Go (`go.mod`), Rust (`Cargo.toml`), and Java (`pom.xml` / `build.gradle`) detection across frameworks and start commands. |
| Sandbox testing & isolation | Hardened | Isolated containers, cgroup limits, `restricted_egress` internal networking + allowlist/proxy env policy (`docker_provider.py`), and per-tenant Docker networks (`agentcloud-tenant-<hash>`). |
| AI remediation | Wired & context-rich | `RealAgentAdapter` invokes `RemediationOrchestrator.remediate(...)` with `SandboxTools`, passing prior `test_failure_summary` and `previous_files_changed` across retry turns (`prompts.py`, `remediation_agent.py`), plus LLM token logging. |
| Deployment, routing & zero-downtime | Done | `SqlDurableDeploymentStore` in PostgreSQL (`deployment_db_store.py`), Redis lock (`tasks.py`), blue/green `-next` swap + rollback on failed startup (`app_runtime.py`), Traefik routing, and guided `POST /deployments/{id}/secrets/test-connection`. |
| App inspection decoupling | Done | `docker-tester` exposes authenticated `/apps/{target_id}/inspect`, `/metrics`, `/processes`, `/security` (`app_inspector.py`); backend `live_container_inspector.py` delegates via HTTP `DockerTesterClient` with bearer auth. |
| Observability & alerting | Done | Postgres tables `metric_samples`, `llm_usage_logs`, `alert_events`; cooldown-protected webhook/SMTP alerting (`services/alerting.py`); `GET /deployments/{id}/alerts`; `/admin` **LLM Token Telemetry** tab. |
| Platform docs, status & legal | Done | Live Next.js pages at `/docs`, `/status`, and `/legal`, linked from `Navbar` and `PublicNavbar`. |
| Secrets hygiene | Hardened | Startup validation rejects missing prod secrets; `.pem` untracked and ignored; `run.sh` has no fallback token. **Operational step:** rotate any historically exposed keys outside the repo before public launch. |
| Billing, orgs & custom domains | Remaining (Commercial P2) | Per-user pipeline caps exist; multi-org RBAC workspaces, Stripe subscriptions/invoices, and automated custom CNAME verification remain for commercial rollout. |

### 2.2 Quality gates (measured after Phase 1–4 completion)

| Check | Result | Command |
|---|---|---|
| Backend tests (`apps/backend/tests`) | **120/120 pass** | `bash scripts/run_all_tests.sh --unit` |
| Repo-scanner tests (`services/repo-scanner/tests`) | **60/60 pass** | `bash scripts/run_all_tests.sh --unit` |
| Docker-tester unit tests (`services/docker-tester/tests/unit`) | **158/158 pass** | `bash scripts/run_all_tests.sh --unit` |
| Security guardrails (`tests/security`) | **20/20 pass** | `.venv/bin/pytest tests/security -q` |
| Frontend Vitest (`apps/web`) | **66/66 pass** (13 files) | `cd apps/web && npm test -- --run` |
| TypeScript & Next.js build (`apps/web`) | **0 errors; 27 routes built** | `cd apps/web && npx tsc --noEmit && npm run build` |
| Alembic migrations (`alembic`) | **Applied through `005`** | `.venv/bin/alembic upgrade head` |

---

## 3. Remaining Operational / Commercial Items (Outside Core Engineering Scope)

1. **External Secret Rotation**: Rotate previously exposed `.env` credentials (`GEMINI_API_KEY`, `GROQ_API_KEY`, GitHub App private key) in upstream dashboards and rewrite git history if publishing a pre-existing repo.
2. **Commercial Billing & Multi-Org Workspaces**: Stripe checkout/webhooks, plan tiers, and multi-member organization RBAC if launching paid tiers.
3. **Ephemeral Base Image Pre-baking & Custom Domain DNS Automation**: Optional speed/UX enhancements for air-gapped sandboxes and BYO custom domains (`CNAME` TLS routing).
