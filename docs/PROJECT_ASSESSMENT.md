# AgentCloud: Overall Project Assessment

Assessed and updated 2026-11-11 from the repository, full unit test runs, TypeScript checks, and the running stack after completing P0 security, RBAC, admin API, and test-suite fixes.

## 1. Verdict

| Dimension | Score | One-line summary |
|---|---|---|
| Core product loop (connect repo → scan → sandbox → deploy → live URL) | **~75%** | Works end to end for one real repo (`ai_algo_backend`), though dual deployment stores still exist. |
| Observability | **~85%** | Per-project and platform telemetry are live and now server-enforced for admins. |
| Security and multi-tenancy | **~75%** | Bearer auth, owner scoping, admin RBAC, and prod secret checks are enforced. Historical secret rotation and per-tenant networks remain. |
| Test health and CI | **~90%** | All unit suites pass (`111` backend, `153` docker-tester unit, `57` repo-scanner, `66` web) and CI now runs TS + Vitest + pytest. |
| Production readiness | **~55%** | Startup secret checks & admin gates added; still lacks HA, single unified Postgres store, and zero-downtime redeploys. |
| Non-technical readiness (docs, onboarding, positioning) | **~55%** | Strong engineering docs; still missing end-user docs, billing/quotas, alerting, and legal/compliance pages. |

**Overall: a solid, test-verified beta platform (~72%) — P0 blockers are resolved, with store consolidation, secret rotation, and P1/P2 product capabilities left before general public launch.**

## 2. Technical assessment

### 2.1 Completeness by capability

| Capability | Status | Evidence and remaining gaps |
|---|---|---|
| GitHub App auth and repo discovery | Done (partial automation) | OAuth, installation tokens, and repo listing work. **Left:** `/github/webhook` receiver for auto-deploy on push. |
| Repository scanner | Done for Node and Python | Detects framework, port, DB, env vars, and Dockerfile. Scanner drives UI cards. **Left:** Go, Rust, and Java detectors. |
| Sandbox testing | Done (with network caveat) | Isolated containers with cgroup limits, health probes, and 6-point hardening checks. **Left:** True `restricted_egress` allow-list & per-tenant Docker networks. |
| AI remediation | Partly done | Agent can write Dockerfiles and patches with Git diff preview. **Left:** Full multi-turn retry orchestration loop and GitHub PR generation automation. |
| Deployment and routing | Done (with scaling limits) | Container, Traefik path-prefix & subdomain routing, live HTTPS URL. **Left:** Multi-component deploys and zero-downtime blue/green redeploys. |
| Secrets vault & startup hygiene | Hardened | AES/Fernet encryption; `config.py` & `main.py` reject missing `JWT_SECRET_KEY` / `SECRETS_ENCRYPTION_KEY` in production; `.pem` untracked and fallback token removed from `run.sh`. **Left:** Rotate previously committed `.pem`/API keys & purge from git history if public. |
| Observability | Done & Protected | Host/container telemetry, cgroup metrics, HTTP probe latency, logs, and warning engine; `/observability/*` now requires server-verified `admin` role. **Left:** Alert routing (email/Slack) when warnings trigger. |
| Admin console (`/admin`, `/metrics`) | Live-backed | Gated server-side (`require_admin` / `require_admin_user`) and UI-verified strictly on `user.role === "admin"`; `/api/admin/users` & `/api/admin/sandboxes` serve live Postgres and Docker metrics. **Left:** Real LLM token/cost metering persistence. |
| Billing, quotas, and orgs | Missing | Per-user pipeline/app caps exist, `default-org` is static. **Left:** Multi-org workspaces, plans, invoices, and usage metering. |

### 2.2 Quality gates (measured after latest fixes)

| Check | Result | Notes |
|---|---|---|
| Backend tests (`apps/backend/tests`) | **111/111 pass** | Fixed all 10 previously failing tests + added 11 new tests covering 401/403 RBAC & startup secret validation (`test_api.py`). |
| Docker-tester unit tests (`services/docker-tester/tests/unit`) | **153/153 pass** | Fixed both Traefik dynamic config tests by honoring `APPS_ROUTING_MODE` (`subdomain` vs `pathprefix`) in `app_runtime.py`. |
| Repo-scanner tests (`services/repo-scanner/tests`) | **57/57 pass** | Clean pass across analyzer and agent tools. |
| Frontend unit tests (`apps/web`) | **66/66 pass** (13 files) | Clean pass across API clients, hooks, and UI components. |
| TypeScript typecheck (`apps/web`) | **0 errors** | Strictly clean via `npx tsc --noEmit`. |
| CI workflow (`.github/workflows/ci.yml`) | Updated | Now runs `run_all_tests.sh --unit` **plus** `web-checks` (`npx tsc --noEmit` and `npm test -- --run`). |
| Lint & Docker integration | Partial | `ruff` CI step still only checks `E9,F63,F7,F82`. Local integration tests hit `/tmp/agentcloud_sandboxes` permission mismatch (`mldom` owner); run in Docker CI. |

---

## 3. What Was Fixed vs What Is Left

### Resolved in Recent Pass (P0 Security, Auth, RBAC, Admin & Tests)
1. **Deployment & Sandbox Authentication**: Enforced bearer-session authentication (both opaque GitHub App tokens and `/api/auth/login` JWTs) + `owner_key` / `is_admin` authorization across `/deployments/*` (including `/orchestrate`, `/status`, `/stream`, `/cancel`, `/approve`), `/remediate/*`, and `/sandboxes/*`. Removed all unauthenticated fallbacks and `get_optional_session` bypasses.
2. **Server-Side Admin RBAC**: Exposed `role` (`"admin"` via `is_superuser`) on `UserResponse`, JWT claims, and `/auth/me`; locked `/observability/server`, `/observability/components/{name}/processes`, and `/api/admin/*` behind `401`/`403` admin checks; removed email/username heuristics from `/metrics` and added server-verified gating to `/admin`.
3. **Real Admin Endpoints**: Added `/api/admin/users`, `/api/admin/users/{id}/status`, and `/api/admin/sandboxes` and removed hardcoded user/sandbox arrays from `/admin`.
4. **Secrets Hygiene**: Enforced fail-fast startup validation for `JWT_SECRET_KEY` and `SECRETS_ENCRYPTION_KEY` in `production`, removed hardcoded fallback `DOCKER_TESTER_TOKEN` in `run.sh`, added `*.pem` to `.gitignore`, and untracked the `.pem` key file.
5. **12 Test Failures Fixed**: Fixed `DurableDeploymentStore.get()` reloading stale disk snapshots over in-memory mutations, restored `USE_CELERY` dispatching in `/deployments/orchestrate`, fixed `resolve_deployment` and fixture isolation in `test_sandbox_api.py`, updated `traefik_dynamic_config()` mode branching in `app_runtime.py`, and fixed error propagation in `list_deployments`.

---

## 4. Remaining Work Backlog (What Is Left)

### High Priority (Before General External / Multi-User Launch)
1. **Rotate Historical Credentials**: Rotate the previously committed GitHub App private key (`.pem`), local `.env` API keys (`GEMINI_API_KEY`, `GROQ_API_KEY`), and `DOCKER_TESTER_TOKEN`, and purge them from git history if the repository is public.
2. **Unify the Two Deployment Stores**: Replace the remaining file-persisted in-memory `DurableDeploymentStore` (`/tmp/agentcloud_durable_deployments.pkl`) with full PostgreSQL persistence (`PostgresDeploymentStore` / `SqlAlchemyDeploymentStore`) so orchestration state survives multi-replica restarts natively without local disk coupling.
3. **Network & Tenant Isolation**: Create per-tenant Docker networks for deployed apps (instead of one shared `agentcloud-apps` bridge) and enforce a real `restricted_egress` domain/IP allow-list inside sandboxes.
4. **Live Log / Inspector Decoupling**: Move remaining `live_container_inspector.py` Docker calls into `docker-tester` HTTP APIs so the backend API container needs zero direct Docker socket access.

### Medium Priority (P1 — Reliability & Core UX)
5. **GitHub Webhook Receiver (`/github/webhook`)**: Verify HMAC webhook signatures and trigger automatic scan/redeploy on branch pushes.
6. **Alerting & Status Operations**: Wire the warning engine (`warning_engine.py`) to real notification channels (Slack / email / webhook) plus an uptime status page.
7. **Database Onboarding Flow**: Implement either managed DB provisioning or a guided "bring your own `DATABASE_URL`" flow for repos blocked by missing database secrets.
8. **AI Remediation Loop & PR Generation**: Complete multi-turn retry resilience and automated pull-request creation (`ENABLE_OPEN_PR`) from validated sandbox patches (`LEFTOVER_WORK.md`).
9. **Remove / Separate Remaining UI Simulations**: Clearly sandbox or replace illustrative mock/simulation views (`InteractiveConsolePreview`, `/services` packet simulator, legacy narrative steps) and track real LLM token/cost telemetry in `/api/admin`.

### Lower Priority (P2 — Scale, Commercial & Compliance)
10. **Expanded Language Coverage & Zero-Downtime Deploys**: Add Go, Rust, and Java AST detectors; support multi-component monorepos (frontend + backend + worker per repo) and rolling/blue-green Traefik handoffs.
11. **Commercial & Billing Layer**: Real organizations/teams (replacing static `default-org`), usage metering, plan limits, and Stripe/billing integration.
12. **End-User Docs, Trust & Compliance**: Write developer-facing docs (supported stacks, security model, troubleshooting), add custom domains, privacy policy, terms of service, and searchable audit logs.
13. **Expand Linting & Clean Test Temp Dirs**: Expand CI Ruff rules beyond `E9,F63,F7,F82`, enforce `npm run lint` in CI, and align `/tmp/agentcloud_sandboxes` permissions for local Docker integration runs.
