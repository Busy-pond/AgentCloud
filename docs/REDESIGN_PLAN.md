# AgentCloud Frontend Redesign Implementation Plan
**Document Version:** 1.0  
**References:** [Frontend Requirements Document (FRD v2.0)](../brain/686279a1-bf7e-49e0-b158-1f09175952ff/frontend_requirements_document.md), [Design Specification (`design.md`)](design.md)  
**Target Subsystem:** `apps/web` (Next.js 15, Tailwind CSS, TypeScript)  
**Objective:** Replace "AI-heavy" visual gimmicks and fragmented mock data with a high-density, real-world cloud developer console (Linear / Vercel / Railway / Supabase standard).

---

## 1. Executive Summary & Goals

### 1.1 Core Problems in Current Implementation
1. **AI Demo Aesthetic vs. Production Tool**: Unused WebGL canvas shaders (`liquid-chrome.tsx`), retro 8-bit arcade fonts (`Press Start 2P`), and heavy cyan/indigo radial glows distract from actual operations.
2. **Component Fragmentation**: `ProjectOverview.tsx` still uses hardcoded mock data and `localStorage`, while `page.tsx` uses `projectsApi`.
3. **Missing Operational Dev Tools**: The current UI lacks a true virtualized ANSI terminal (with regex search and auto-scroll locks), a split/unified Git Diff Studio, and a cryptographic Pre-Deployment Gatekeeper modal.
4. **Unfocused State Machine**: 16 backend states are exposed without cohesive milestone grouping, making pipeline progress hard to digest at a glance.

### 1.2 Target Outcomes
- **Clean Developer Palette**: Dark Zinc-950/900 surfaces, crisp 1px borders (`zinc-800`), and semantic colors strictly reserved for runtime states.
- **Unified 4-Stage Stepper**: Group the 16 backend states into 4 intuitive milestone stages with active micro-status chips and timers.
- **Production-Grade Dev Cockpits**:
  - Virtualized ANSI Terminal with search occurrence counts `[1/14]` and scroll lock.
  - Interactive Git Diff Studio (Split/Unified views, file tree, syntax highlights, GitHub PR export).
  - Cryptographic Gatekeeper Modal displaying SHA-256 hashes and test certification.
  - Secrets Vault with bulk `.env` paste and masked values.
- **100% Real API & SSE Stream**: Completely remove mock `localStorage` fallbacks; route all live data through typed FastAPI clients and `useDeploymentStream`.

---

## 2. Architecture & Design Foundation (Phase 1)

```mermaid
flowchart LR
    subgraph Cleanup["Step 1: Tech Debt Purge"]
        D1["Delete liquid-chrome.tsx"]
        D2["Remove Press Start 2P in globals.css"]
        D3["Remove mock projectStorage.ts"]
    end

    subgraph Foundation["Step 2: Design Tokens & Shell"]
        F1["Dark-Zinc CSS Tokens in globals.css"]
        F2["Refactor Navbar.tsx (48px, Breadcrumbs, ⌘K)"]
        F3["Refactor Sidebar.tsx (220px/52px Collapsible)"]
    end

    subgraph Primitives["Step 3: Real-World UI Primitives"]
        P1["StatusBadge (6px dot, semantic colors)"]
        P2["PipelineStageStepper (4 Stages + Timers)"]
        P3["AnsiTerminal (Search, Scroll-lock)"]
        P4["GitDiffStudio (Split/Unified, File tree)"]
        P5["GatekeeperModal (SHA-256 Sign-off)"]
    end

    Cleanup --> Foundation --> Primitives
```

### Action 1.1: Purge Unused "AI Gimmicks" & Tech Debt
- **Delete**: `apps/web/components/ui/liquid-chrome.tsx` (dead code, WebGL overhead).
- **Clean `globals.css`**:
  - Remove `@import url("https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap");`.
  - Standardize font variables: `--font-sans` to `Inter` / `Geist Sans`, `--font-mono` to `JetBrains Mono` / `Geist Mono`.
  - Strip glowing cyan background radial gradients from layout shells.
- **Deprecate**: `apps/web/lib/projectStorage.ts` and `apps/web/lib/projects.ts` mock initializers.

### Action 1.2: Establish Surface Hierarchy & CSS Tokens
Implement the tokens from Section 3 of `design.md` into `apps/web/app/globals.css`:
- Canvas: `#09090B` (`bg-zinc-950`).
- Card Surface: `#121215` with `border border-zinc-800`.
- Hover Surface: `#18181B` (`bg-zinc-900`).
- Modal / Popover: `#18181B` with `border border-zinc-700 shadow-2xl`.
- Semantic Statuses: Emerald (`#22C55E`), Amber (`#F59E0B`), Red (`#EF4444`), Blue (`#3B82F6`), Violet (`#A855F7`).

### Action 1.3: Redesign Application Shell
- **`apps/web/components/layout/Navbar.tsx`**:
  - Reduce height to fixed `48px` (`h-12`).
  - Add organization switcher and interactive project breadcrumb navigation.
  - Implement Command Bar trigger (`⌘K Search...`) and live platform status indicator (`● All Systems Operational`).
- **`apps/web/components/layout/Sidebar.tsx`**:
  - High-density navigation links with active state indicator (1px left border + subtle `bg-zinc-900`).
  - Collapse toggle (`220px` expanded vs. `52px` compact icon-only).

---

## 3. Core Operational Component Library (Phase 2)

### Component 2.1: `StatusBadge.tsx`
- **Location**: `apps/web/components/ui/StatusBadge.tsx`
- **Spec**:
  - Compact pill format (`h-6 px-2.5 text-xs font-mono font-medium rounded-full`).
  - Displays solid 6px status dot (pulsing only during active processing: `CLONING`, `SCANNING`, `TESTING`, `REMEDIATING`, `BUILDING`, `DEPLOYING`).
  - Strict mapping for all 16 `DeploymentState` values to semantic colors.

### Component 2.2: `PipelineStageStepper.tsx`
- **Location**: `apps/web/components/deployment/PipelineStageStepper.tsx`
- **Spec**:
  - Groups 16 states into 4 core milestones:
    1. **Repository Scan** (`QUEUED`, `CLONING`, `SCANNING`, `SCAN_COMPLETED`).
    2. **Sandbox & Tests** (`SANDBOX_PROVISIONING`, `TESTING`, `PASSED`).
    3. **AI Remediation** (`REMEDIATION_REQUIRED`, `REMEDIATING`, `RE_TESTING`).
    4. **Production Deploy** (`AWAITING_APPROVAL`, `AWAITING_SECRETS`, `BUILDING`, `DEPLOYING`, `RUNNING`).
  - Renders sub-step micro-status tags, duration stopwatch (e.g. `14s`), and failure indicators.

### Component 2.3: `AnsiTerminal.tsx` (Virtual Build & Test Console)
- **Location**: `apps/web/components/sandbox/AnsiTerminal.tsx`
- **Spec**:
  - Dark background (`#0C0C0E`), 12px monospace text, zero flicker.
  - Sticky control ribbon:
    - Real-time search input with match counter `[1/14]` and next/previous arrows.
    - Checkbox toggle: `Auto-scroll to bottom` (automatically pauses on manual scroll up).
    - `Copy All Logs` and `Download .log` actions.
  - Virtualized list rendering via `@tanstack/react-virtual` for datasets exceeding 5,000 lines.

### Component 2.4: `GitDiffStudio.tsx` (AI Patch Inspector)
- **Location**: `apps/web/components/remediation/GitDiffStudio.tsx`
- **Spec**:
  - Left column: File tree list with modified file pills and addition/deletion counters (`+12 / -4`).
  - Right panel: Syntax-highlighted diff engine with toggle between `Unified` and `Split` views.
  - Chunk header expansion (`@@ -18,6 +18,9 @@`).
  - Action ribbon: `Export as GitHub PR` and `Download .patch`.

### Component 2.5: `GatekeeperModal.tsx` (Pre-Deployment Authorization)
- **Location**: `apps/web/components/deployment/GatekeeperModal.tsx`
- **Spec**:
  - Triggers on `AWAITING_APPROVAL` or `BLOCKED`.
  - Displays cryptographic artifact digest (`sha256:7f83b165...`) with one-click copy.
  - Checklist of gate conditions: Test suite pass verification, vulnerability clearance, agent patch audit.
  - Primary button: `Approve & Deploy` (Emerald); Secondary button: `Reject & Cancel` (Outline Zinc).

### Component 2.6: `SecretsTable.tsx` (Environment Vault)
- **Location**: `apps/web/components/settings/SecretsTable.tsx`
- **Spec**:
  - Key-value row table with uppercase enforcement on keys.
  - Value masking (`••••••••••••••••`) with reveal eye toggle.
  - Environment scope chips (`Production`, `Preview`, `Development`).
  - "Paste .env" slide-over drawer parsing raw env files into structured rows.

---

## 4. Page-by-Page Redesign & Integration (Phase 3)

```mermaid
flowchart TD
    P1["/projects (Projects Catalog)"] -->|Click Project| P3["/projects/[id] (Project Overview & Scan)"]
    P2["/projects/new (Creation Wizard)"] -->|Create| P3
    
    P3 --> P4["/projects/[id]/deploy (Pipeline & Sandbox Console)"]
    P3 --> P5["/projects/[id]/fixes (AI Remediation Studio)"]
    P3 --> P6["/projects/[id]/settings (Secrets & Branch Rules)"]
```

### Route 3.1: Projects Dashboard (`/projects`)
- **File**: `apps/web/app/projects/page.tsx`
- **Changes**:
  - High-density table/card view replacing oversized cards.
  - Columns: Project Name, Connected Repo, Active Branch, Commit SHA (`font-mono`), Status Badge, Last Deployed Timestamp, Quick Actions (`Open URL`, `Settings`).
  - Instant client-side search and status filter pills (`All`, `Deployed`, `Processing`, `Failed`).

### Route 3.2: Project Creation Wizard (`/projects/new`)
- **File**: `apps/web/app/projects/new/page.tsx`
- **Changes**:
  - 4-step linear wizard with clean progress indicator:
    1. Repository selection (GitHub App authorized list or custom Git URL).
    2. Branch and monorepo subdirectory path (e.g. `apps/backend`).
    3. Framework preset detection and initial environment variables.
    4. Review and trigger initial pipeline.

### Route 3.3: Project Mission Control (`/projects/[id]`)
- **Files**: `apps/web/app/projects/[id]/page.tsx`, delete obsolete `ProjectOverview.tsx`.
- **Changes**:
  - Mount persistent top header with breadcrumb, commit SHA, branch name, and primary actions (`Deploy New`, `Live URL`).
  - Integrate `PipelineStageStepper` across all subroutes.
  - Primary body: Tabbed views (`Overview & Scan`, `Pipeline & Console`, `AI Fixes`, `Settings`).
  - Subsystem 1: `RepositoryScannerView` rendered with categorized issue counts, AST classification tags, and file links.

### Route 3.4: Pipeline & Sandbox Console (`/projects/[id]/deploy`)
- **File**: `apps/web/app/projects/[id]/deploy/page.tsx`
- **Changes**:
  - Connect `useDeploymentStream` directly to backend SSE endpoint `GET /deployments/{id}/stream`.
  - Embed `AnsiTerminal` receiving real-time build and test runner logs.
  - Display ephemeral container specs (Allocated CPU, Memory limit, Port bindings, Container ID).
  - Mount `GatekeeperModal` when state shifts to `AWAITING_APPROVAL` or `BLOCKED`.

### Route 3.5: AI Remediation Studio (`/projects/[id]/fixes`)
- **File**: `apps/web/app/projects/[id]/fixes/page.tsx`
- **Changes**:
  - Refactor `RemediationAgentView` into `GitDiffStudio`.
  - Iteration selector (`Attempt 1 of 3`, `Attempt 2 of 3`).
  - Direct GitHub PR export integration via modal calling `POST /remediate/export-pr`.

### Route 3.6: Settings & Secrets Vault (`/projects/[id]/settings`)
- **File**: `apps/web/app/projects/[id]/settings/page.tsx`
- **Changes**:
  - Replace raw inputs with `SecretsTable`.
  - Branch deployment policy switches (`Deploy on push to main`, `Require manual sign-off gate`).
  - Danger Zone: Double-confirmation project deletion dialog.

---

## 5. State Management & Real-Time Protocol (Phase 4)

### Action 4.1: Solidify SSE Stream Hook (`useDeploymentStream.ts`)
- **File**: `apps/web/lib/hooks/useDeploymentStream.ts`
- **Hardening Requirements**:
  1. **Batch Log Rendering**: Implement a 50ms buffer to throttle state updates when sandboxes emit massive log bursts, maintaining 60 FPS UI performance.
  2. **Exponential Backoff**: Reconnection strategy on connection drops (1s, 2s, 4s, 8s, max 15s).
  3. **Event Typing**: Handle `STATE_CHANGED`, `LOG`, `STAGE_UPDATE`, `COMPLETED`, `ERROR`, `PING`.

### Action 4.2: Standardize API Client & Error Boundaries
- **File**: `apps/web/lib/api/client.ts`
- **Requirements**:
  - Include Bearer token from cookies/headers on all requests.
  - Automatic `401 Unauthorized` token refresh handling via `POST /api/auth/refresh`.
  - React Query / SWR cache invalidation keys (`['projects']`, `['deployment', id]`, `['scan', id]`).

---

## 6. Implementation Schedule & File-by-File Matrix

| Phase | Target File | Action | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| **Phase 1** | `apps/web/components/ui/liquid-chrome.tsx` | **Delete** | File removed; bundle size reduced. |
| **Phase 1** | `apps/web/app/globals.css` | **Refactor** | `Press Start 2P` removed; Dark-Zinc semantic tokens implemented. |
| **Phase 1** | `apps/web/components/layout/Navbar.tsx` | **Refactor** | Fixed 48px height, breadcrumbs, search shortcut `⌘K`, status dot. |
| **Phase 1** | `apps/web/components/layout/Sidebar.tsx` | **Refactor** | Clean 220px/52px collapsible sidebar with zinc-800 borders. |
| **Phase 2** | `apps/web/components/ui/StatusBadge.tsx` | **Create** | Supports all 16 states with semantic colors and pulsing dots. |
| **Phase 2** | `apps/web/components/deployment/PipelineStageStepper.tsx` | **Create** | 4-stage stepper with sub-status micro-tags and timers. |
| **Phase 2** | `apps/web/components/sandbox/AnsiTerminal.tsx` | **Create** | Search with match counter, auto-scroll lock, copy all, ANSI colors. |
| **Phase 2** | `apps/web/components/remediation/GitDiffStudio.tsx` | **Create** | Unified/Split modes, file tree, diff highlights, PR dispatch. |
| **Phase 2** | `apps/web/components/deployment/GatekeeperModal.tsx` | **Create** | SHA-256 verification, test certification, approve/reject handlers. |
| **Phase 2** | `apps/web/components/settings/SecretsTable.tsx` | **Create** | Key-value grid, masking, eye reveal, bulk .env import drawer. |
| **Phase 3** | `apps/web/app/projects/page.tsx` | **Refactor** | High-density project catalog with search and status filters. |
| **Phase 3** | `apps/web/app/projects/new/page.tsx` | **Refactor** | 4-step wizard with repo picker and monorepo path config. |
| **Phase 3** | `apps/web/app/projects/[id]/page.tsx` | **Refactor** | Mounts stepper, header ribbon, and scanner inspection views. |
| **Phase 3** | `apps/web/app/projects/[id]/deploy/page.tsx` | **Refactor** | Live SSE integration, AnsiTerminal, and GatekeeperModal. |
| **Phase 3** | `apps/web/app/projects/[id]/fixes/page.tsx` | **Refactor** | Integrates GitDiffStudio and iteration patch history. |
| **Phase 3** | `apps/web/app/projects/[id]/settings/page.tsx` | **Refactor** | Integrates SecretsTable and branch gate policies. |
| **Phase 4** | `apps/web/lib/hooks/useDeploymentStream.ts` | **Refactor** | Log throttling (50ms buffer) and exponential backoff. |
| **Phase 4** | `apps/web/lib/projectStorage.ts` | **Delete** | Mock localStorage removed; replaced by direct API calls. |

---

## 7. Verification & Definition of Done

- **Zero AI Gimmicks**: No WebGL shaders, retro arcade fonts, or glowing rainbow borders exist in `apps/web`.
- **Zero Mock Storage**: `localStorage` is no longer used for project data or fake deployment pipelines.
- **Log Performance**: The terminal viewer renders 5,000 log lines with active search without exceeding 16ms frame budgets (60 FPS).
- **Layout Stability**: Cumulative Layout Shift (CLS) = 0 across all page loads and tab transitions.
- **Accessible & Keyboard Ready**: Full keyboard navigation across modals (`Esc`), tabs, and search shortcuts (`⌘K`, `/`).
- **Cryptographic Gate Certified**: Sign-off modal correctly captures and verifies the SHA-256 hash before permitting container launch.

