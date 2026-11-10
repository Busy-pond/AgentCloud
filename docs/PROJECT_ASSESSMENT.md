# AgentCloud: Overall Project Assessment

Assessed 2026-11-11 from the repository, test runs, a TypeScript check, and the running stack.

## 1. Verdict

| Dimension | Score | One-line summary |
|---|---|---|
| Core product loop (connect repo → scan → sandbox → deploy → live URL) | **~75%** | Works end to end for one real repo (`ai_algo_backend`) with manual help. |
| Observability | **~70%** | Per-project and platform telemetry are real. Access control is weak. |
| Security and multi-tenancy | **~40%** | Several routes are unauthenticated and the admin gate is client-side only. |
| Test health and CI | **~65%** | Frontend and services are green. The backend has 10 failing tests. |
| Production readiness | **~45%** | Deploy config exists but there is no HA, per-tenant isolation or secrets hygiene. |
| Non-technical readiness (docs, onboarding, positioning) | **~55%** | Strong engineering docs. Missing user-facing docs, billing and support. |

**Overall: a strong advanced prototype (about 60%), not yet a production product.**

## 2. Technical assessment

### 2.1 Size and structure
- Monorepo, 143 commits, 4 Alembic migrations, a CI workflow and 58 test files.
- Code size (Python and TS):
  - backend, 10.9k lines
  - web app, 6.4k
  - web components, 11.7k
  - web lib, 2.3k
  - docker-tester, 5.1k
  - repo-scanner, 8.4k
- Services: Next.js web app, FastAPI backend with Celery and Redis workers, Docker-tester sandbox runtime, repo-scanner (AST analysis plus remediation agent), Traefik ingress, Cloudflare tunnel and Postgres.

### 2.2 Completeness by capability

| Capability | Status | Evidence and gaps |
|---|---|---|
| GitHub App auth and repo discovery | Done | OAuth, installation tokens and repo listing. There is no webhook receiver (`/github/webhook`), so no auto-deploy on push. |
| Repository scanner | Done for Node and Python | Detects framework, port, DB, env vars and Dockerfile. Go, Rust and Java are not covered. Scanner output now drives the UI cards. |
| Sandbox testing | Done | Isolated containers with cgroup limits, health probes and a 6-point hardening check. `restricted_egress` is not a real allow-list. |
| AI remediation | Partly done | Agent can write Dockerfiles and patches. Multi-turn retry and PR generation are in `LEFTOVER_WORK.md` as P0. |
| Deployment and routing | Done | Container, Traefik path-prefix routing and a live URL. Redeploy has brief downtime. Only one component per repo. |
| Secrets vault | Works, with caveats | AES/Fernet encryption. A missing `SECRETS_ENCRYPTION_KEY` caused an earlier error. The JWT secret has an insecure default. |
| Observability | Done | Host and container telemetry, per-project cgroup metrics, HTTP probe latency, logs and a warning engine. |
| Admin console | Mock | The `/admin` user, sandbox and LLM tables are hardcoded arrays. |
| Billing, quotas and orgs | Missing | `default-org` is a static label. Per-user limits exist but no plans or metering. |

### 2.3 Quality gates (measured)

| Check | Result |
|---|---|
| Frontend unit tests | **66/66 pass** (13 files) |
| docker-tester unit tests | 151 pass, **2 fail** (Traefik config feed tests) |
| repo-scanner tests | **57/57 pass** |
| Backend tests | 90 pass, **10 fail** |
| TypeScript typecheck | **0 errors** after this session's fixes (it was 11 before) |
| Lint in CI | Only syntax and undefined-name rules (`E9,F63,F7,F82`) |

- **The 10 backend failures are not caused by this session's work.** A clean checkout of `HEAD` fails the same 10 tests.
  - Causes: the test suite expects every route to need a bearer session, but the durable-store routes are open.
  - Other causes: celery dispatch, gatekeeper and cancellation tests drifted from the code.
- **Fixed in this pass:**
  - An 11th regression I had introduced: the secrets endpoint returned an extra `url` key.
  - Seven TypeScript errors I introduced, plus four existing ones. The type definitions now include `LIVE`, `STOPPED`, `events`, `role`, `root` and `start_command`.
- Docker integration tests exist but only run in CI.

### 2.4 Security findings (highest priority)

1. **Unauthenticated deployment routes.**
   - `GET /deployments`, `GET /deployments/{id}`, `/stream`, `/status`, `/approve` (with an approver body) and `/cancel` (with no auth header) work without a session. This is the cause of the failing auth tests.
   - Any caller can list repos, scan reports and container logs, and can approve or cancel pipelines.
2. **Platform telemetry is not protected server-side.**
   - `GET /observability/server` and `/observability/components/*` need no token.
   - The admin-only `/metrics` page I added is a client-side check based on email or username heuristics. It hides the UI but does not secure the data.
   - `/admin` has no role check either. Real role-based access (a role claim in the session, enforced in FastAPI) is still required for "admin only".
3. **Secrets hygiene.**
   - `JWT_SECRET_KEY` falls back to a public default.
   - Real tokens appear in the repo's `.env` files and the GitHub private key `.pem` sits in the repo root.
   - Rotate these, move them to a secret manager and add them to `.gitignore`.
   - I also wrote the docker-tester token into `.env` and `run.sh` as a dev fallback. Remove that before sharing the repo.
4. **Isolation limits.** All apps share one Docker network, so there is no per-tenant isolation. The sandbox has full egress during clone.
5. **Exposed ports and dev settings.** `docker-tester` runs with Docker socket access and bearer-token auth only.

### 2.5 Technical debt and reliability
- State lives in two stores (in-memory `DurableDeploymentStore` and Postgres `DeploymentStore`), and routes fall back between them. This causes the inconsistent auth behaviour above.
- Backend startup is fragile: `--reload` watching `node_modules` previously hung the server (fixed by `--reload-dir`). I also fixed a circular `deployment_store` import.
- Several UI components still contain demo or placeholder content (`InteractiveConsolePreview`, the services map, the 14-step remediation narrative). They are labelled as simulations, but visitors may read them as live data.
- Live inspector depends on Docker socket access from the API process, so it only works when the backend runs on the Docker host.

## 3. Non-technical assessment

### 3.1 Strengths
- **Clear value proposition:** "point at a GitHub repo, get a verified, live HTTPS app".
- **Credible demo:** a real Node.js and MongoDB repo is deployed at `https://agentcloud.kiitroboticsociety.in/apps/ai-algo-backend-c71ecb` with live health, CPU, memory and logs.
- **Good UX flow:** the project card opens observability when deployed, and shows the setup flow before that. The pipeline is collapsed behind a button. A live confirmation page shows the link.
- **Strong engineering documentation:** README, architecture docs, `IMPLEMENTATION_STATUS.md`, `LEFTOVER_WORK.md` and a contributing guide.

### 3.2 Gaps
- **No end-user documentation:** nothing aimed at app developers, such as supported stacks, what happens to their code and secrets, or troubleshooting.
- **Onboarding friction:** a repo with a missing database URL or secret blocks the pipeline. The UI shows the blockers, but there is no managed database option ("create new database" is listed but not implemented).
- **No commercial layer:** no plans, usage metering, invoices or quotas by tier.
- **No operational readiness:** no uptime monitoring, alerting channel (email, Slack), incident process or status page. The warning engine detects problems but does not notify anyone.
- **Compliance and trust:** no privacy policy, terms of service, data retention policy or audit trail UI.
- **Branding and domain:** the app slug is derived from the repo name, and custom domains are not supported.

## 4. Risks

| Risk | Likelihood | Impact |
|---|---|---|
| Unauthenticated routes expose project data or allow pipeline actions | High | High |
| Leaked tokens or key in repo history | Medium | High |
| Single host, single Docker daemon, no HA | High | Medium |
| Stack coverage too narrow for general users | Medium | Medium |
| Demo content mistaken for live features | Medium | Low |

## 5. Recommended roadmap

**P0 (before any external users)**
1. Enforce bearer sessions on every `/deployments/*`, `/sandboxes/*` and `/observability/*` route, and scope data to the owner.
2. Add real roles: put `role` in the session and require `admin` for `/observability/*` and `/admin`. Replace the client-side heuristic.
3. Rotate and remove committed secrets. Require `JWT_SECRET_KEY` and `SECRETS_ENCRYPTION_KEY` at startup.
4. Fix the 10 failing backend tests and 2 docker-tester tests. Make CI run the full pytest suite and a TypeScript typecheck.
5. Unify the two deployment stores.

**P1**
6. GitHub webhook receiver for auto-deploy on push.
7. Alerting from the warning engine to email or Slack.
8. Replace the hardcoded admin tables with real data.
9. Managed database or "bring your own URL" flow for DB-blocked repos.
10. Per-tenant networks and an egress allow-list.

**P2**
11. More language detectors (Go, Rust, Java), multi-component deploys and zero-downtime redeploys.
12. User docs, status page, terms and privacy, plans and quotas.

## 6. Changes made while running this assessment
- Fixed the secrets response regression (`apps/backend/deployment_routes.py`).
- Fixed all TypeScript errors in the web app by updating `lib/api/types.ts` and `lib/api/authApi.ts` (typecheck went from 11 errors to 0).
- No other code was changed. The backend test failures listed above were left as they are because fixing them means deciding on the auth model.
