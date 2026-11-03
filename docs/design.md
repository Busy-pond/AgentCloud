# AgentCloud Design Specification (`design.md`)
**Document Status:** Approved Production Standard  
**Design Paradigm:** Real-World Cloud Developer Platform (Linear / Vercel / Railway / Supabase Standard)  
**Target Application:** `apps/web` (Next.js 15, Tailwind CSS, Radix UI Primitives)  

---

## 1. Executive Summary & Design Philosophy

### 1.1 The Problem with "AI-Heavy" UI
Traditional "AI-heavy" interfaces suffer from predictable anti-patterns:
- **Visual Gimmicks**: Canvas shaders (`liquid-chrome.tsx`), pulsating neon gradients, 8-bit arcade fonts (`Press Start 2P`), and decorative 3D elements that distract from mission-critical tasks.
- **Low Information Density**: Oversized cards with excessive white space, forcing engineers to scroll endlessly to find deployment logs, test failures, or commit hashes.
- **Unreliable Interactivity**: Slow generative typing effects, vague status messages ("Thinking...", "Magic happening..."), and missing real-world operational controls (such as retry, cancel, search in logs, copy hash).

### 1.2 The Production Developer Platform Standard
AgentCloud is an infrastructure and deployment automation platform. Its frontend must embody the design maturity of **Vercel, Railway, Linear, Supabase, and GitHub Actions**:
1. **High Information Density**: Compact tables, monospace IDs/digests, tight vertical rhythm, and scan-friendly hierarchy.
2. **Predictable & Fast**: Zero decorative layout shifts, instantaneous transitions, optimistic UI updates, and sub-100ms feedback.
3. **Disciplined Semantic Colors**: Dark-zinc neutral foundation. Colors are functional signals, not decorative wallpaper:
   - **Green**: Healthy, running, tests passed.
   - **Amber**: Gate approval pending, warning, quota approaching limit.
   - **Red**: Pipeline failure, test assertion error, security vulnerability.
   - **Blue**: Active background computation (cloning, building, running tests).
   - **Violet / Purple**: AI remediation patch (clean chip/badge, never glowing rainbow borders).
4. **DevOps Ergonomics**: Keyboard shortcuts (`⌘K`, `Esc`), real ANSI terminal logs with search and scroll-lock, copyable SHA-256 hashes, and split/unified diff viewers.

---

## 2. Typography & Layout System

### 2.1 Font Stack
```css
/* Interface Font */
--font-sans: 'Geist Sans', 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;

/* Monospace & Code Font */
--font-mono: 'Geist Mono', 'JetBrains Mono', 'Fira Code', Menlo, Monaco, monospace;
```
> [!IMPORTANT]
> Deprecate and remove decorative fonts (`Press Start 2P`, retro arcade typography) and canvas shaders (`liquid-chrome.tsx`) from the production application bundle.

### 2.2 Type Scale & Hierarchy

| Role | Size / Line-Height | Weight | Tracking | Usage |
| :--- | :--- | :--- | :--- | :--- |
| **Page Title** | 20px / 28px (`text-xl`) | 600 (Semibold) | `-0.015em` | Top-level view headers |
| **Section Header** | 15px / 22px (`text-sm`) | 600 (Semibold) | `-0.01em` | Panel titles, tab headings |
| **Body (Default)** | 13px / 20px (`text-[13px]`) | 400 (Regular) | `normal` | Table content, descriptions, forms |
| **Label / Subtext** | 12px / 16px (`text-xs`) | 500 (Medium) | `normal` | Metadata, timestamps, helper text |
| **Micro Caption** | 11px / 14px (`text-[11px]`) | 500 (Medium) | `0.02em` | Uppercase table headers, badge tags |
| **Monospace / Code** | 12px / 18px (`font-mono text-xs`) | 400 (Regular) | `normal` | Hashes, terminal logs, file paths, diffs |

### 2.3 Spatial Scale & Density Grid
- Base unit: **4px grid** (`4px`, `8px`, `12px`, `16px`, `20px`, `24px`, `32px`, `48px`).
- Form inputs: Height `36px` (`h-9`), padding `px-3 text-xs`, rounded `rounded-md` (`6px`).
- Buttons: Height `32px` (`h-8 text-xs font-medium px-3`) or compact `28px` (`h-7 text-xs px-2.5`).
- Tables: Row height `40px` (`h-10 px-4 text-[13px] border-b`).
- Card padding: `p-4` or `p-5` with crisp `border border-zinc-800 bg-zinc-900/50`.

---

## 3. Color Tokens & Surface Hierarchy

AgentCloud uses a **Zinc / Slate neutral base** where surfaces layer naturally without blurry box shadows.

```mermaid
flowchart TD
    Canvas["Level 0: Canvas (#09090B / zinc-950)"] --> Shell["Level 1: Layout Shell & Sidebar (#0C0C0E / zinc-900/60)"]
    Shell --> Card["Level 2: Cards & Data Tables (#121215 / zinc-900/80 + border-zinc-800)"]
    Card --> Hover["Level 3: Hover States & Dropdowns (#18181B / zinc-800)"]
    Card --> Modal["Level 4: Modals, Drawers & Popovers (#18181B + border-zinc-700)"]
```

### 3.1 Dark Mode Semantic Tokens (Default)

```css
:root {
  /* Canvas & Surfaces */
  --bg-canvas: #09090b;            /* zinc-950: Main background */
  --bg-surface: #121215;           /* Card & container background */
  --bg-surface-hover: #18181b;     /* zinc-900: Row/button hover */
  --bg-surface-active: #27272a;    /* zinc-800: Pressed state */
  --bg-overlay: #18181b;           /* Modals, popovers, dropdowns */

  /* Borders & Dividers */
  --border-subtle: #1e1e24;        /* Inner card dividers */
  --border-default: #27272a;       /* zinc-800: Standard 1px container border */
  --border-hover: #3f3f46;         /* zinc-700: Focus/hover border */

  /* Foreground / Typography */
  --text-primary: #fafafa;         /* zinc-50: Headers & primary text */
  --text-secondary: #a1a1aa;       /* zinc-400: Subtitles & field labels */
  --text-muted: #71717a;           /* zinc-500: Timestamps & inactive states */
  --text-disabled: #52525b;        /* zinc-600: Inactive buttons */

  /* Functional Status Indicators */
  --status-success: #22c55e;       /* emerald-500: Healthy, passed, deployed */
  --status-success-bg: rgba(34, 197, 94, 0.1);
  --status-warning: #f59e0b;       /* amber-500: Gate approval, warning */
  --status-warning-bg: rgba(245, 158, 11, 0.1);
  --status-error: #ef4444;         /* red-500: Test failure, error, blocker */
  --status-error-bg: rgba(239, 68, 68, 0.1);
  --status-progress: #3b82f6;      /* blue-500: Active building, cloning */
  --status-progress-bg: rgba(59, 130, 246, 0.1);
  --status-ai: #a855f7;            /* purple-500: AI patch & remediation */
  --status-ai-bg: rgba(168, 85, 247, 0.1);
}
```

---

## 4. Application Shell & Navigation Architecture

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│ [Logo] AgentCloud  /  [Acme Org ▾]  /  [api-gateway ▾]   [ ⌘K Search... ]    [Doc] [Bell] [User] │
├──────────────┬───────────────────────────────────────────────────────────────────────────────────┤
│ ❖ Projects   │ api-gateway                                          [Deploy New] [Settings] [URL]│
│ ⎇ Deployments│ Active Commit: e4b819f  •  Branch: main  •  State: [● RUNNING]                    │
│ ⛨ Scanner    ├───────────────────────────────────────────────────────────────────────────────────┤
│ 🧪 Test Runs │ [1. Repository Scan]   [2. Sandbox & Tests]   [3. AI Fixes (2)]   [4. Live App]   │
│ ✦ AI Fixes   ├───────────────────────────────────────────────────────────────────────────────────┤
│ ⚙ Settings   │                                                                                   │
│              │ (Active Tab Workspace: High-density data grid / ANSI Terminal / Diff Viewer)      │
│              │                                                                                   │
└──────────────┴───────────────────────────────────────────────────────────────────────────────────┘
```

### 4.1 Global Top Bar (`Navbar.tsx`)
- **Height**: Fixed `48px` (`h-12`).
- **Elements (Left to Right)**:
  1. Platform wordmark with monochrome logo icon.
  2. Breadcrumbs: `Workspace / Project Name / Active Deployment ID`.
  3. Global search bar (`⌘K`) with quick jump to projects, logs, or commits.
  4. Documentation link, System status indicator (`● All Systems Normal`), and Account dropdown.

### 4.2 Left Navigation Bar (`Sidebar.tsx`)
- **Width**: `220px` (or collapsed icon-only `52px` on smaller screens).
- **Navigation Items**:
  - `Projects` (Grid/list overview).
  - `Deployments` (Global pipeline timeline).
  - `Sandboxes` (Active Docker ephemeral runtimes).
  - `Admin & Usage` (Token usage, CPU/memory quotas).
- **Footer**: Organization switch, current user info, logout.

---

## 5. Core Operational Component Specifications

### 5.1 Pipeline State Stepper (16 States in 4 Clean Stages)
Instead of overwhelming developers with 16 loose buttons, group the state machine into **4 logical stages** with sub-step micro-status:

```text
[ 1. Repository Scan ✓ ] ─── [ 2. Sandbox & Tests ✓ ] ─── [ 3. AI Remediation (Attempt 2/3) ● ] ─── [ 4. Production Deploy ]
     Analyzed 42 files           18 passed, 2 failed             Applying patch: settings.py                 Pending Sign-Off
```

- **Visual Indicators**:
  - **Completed**: Small checkmark icon `CheckCircle2` (`text-emerald-500`), clean 1px border.
  - **Active Running**: Solid 6px dot with subtle ring pulse (`text-blue-400 bg-blue-500/20`), elapsed time counter (`24s`).
  - **Action Required / Gate**: Amber alert chip `ShieldAlert` with `[Approve]` action button.
  - **Failed**: Crisp crimson tag `XCircle` with failure summary (`2 tests failed`).

### 5.2 Real ANSI Terminal & Build Log Console
The log viewer must handle 10,000+ lines without browser lag or flickering.

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│  ▶ Test Runner Output (docker-sandbox-e918)             [Search...] [1/14] [✓ Auto-scroll] [Copy]│
├──────────────────────────────────────────────────────────────────────────────────────────────────┤
│ 14:02:18.102  INFO   Provisioning sandbox container image agentcloud-sandbox:v2...               │
│ 14:02:19.450  INFO   Cloning git repository https://github.com/acme/api-gateway (main)...        │
│ 14:02:21.082  INFO   Detected Python 3.11 environment. Installing dependencies...               │
│ 14:02:25.890  INFO   Running pytest tests/test_endpoints.py ...                                  │
│ 14:02:26.310  FAIL   tests/test_endpoints.py::test_database_connection FAILED                    │
│ 14:02:26.315  ERROR  OperationalError: could not connect to server: Connection refused           │
│                      Is the server running on host "localhost" and accepting connections?        │
│ 14:02:27.001  WARN   Triggering Member 5 AI Remediation Agent (Attempt 1 of 3)...                │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Key Implementation Details**:
  - Background: `#0C0C0E` with 1px border `#27272A`.
  - Font: `font-mono text-[12px] leading-[18px] text-zinc-300`.
  - Timestamp column: Fixed width, `text-zinc-500 select-none`.
  - Level badge: Fixed width (`INFO` in blue, `WARN` in amber, `FAIL`/`ERROR` in red).
  - Search: Real-time keyword filter highlighting matches with active navigation (`Next / Prev`).
  - Auto-scroll: Locked to bottom by default; unlocks immediately when user scrolls upward.

### 5.3 Git Diff Studio (AI Patch Inspector)
When the AI agent modifies code, developers must review exact changes with precision:

```text
┌───────────────────────────┬──────────────────────────────────────────────────────────────────────┐
│ MODIFIED FILES (2)        │ Dockerfile                                  [Unified] [Split] [Copy] │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────┤
│ 📄 Dockerfile     +4  -1  │ @@ -18,6 +18,9 @@                                                    │
│ 📄 requirements.txt +1 -0 │    ENV PYTHONUNBUFFERED=1                                            │
│                           │ -  EXPOSE 80                                                         │
│                           │ +  EXPOSE 8000                                                       │
│                           │ +                                                                    │
│                           │ +  # Added by AgentCloud Remediation: healthcheck                    │
│                           │ +  HEALTHCHECK CMD curl --fail http://localhost:8000/health || exit 1│
└───────────────────────────┴──────────────────────────────────────────────────────────────────────┘
```

- **Features**:
  - File tree list on left column with addition/deletion pill count (`+4 / -1`).
  - Unified (single column) and Split (side-by-side) toggles.
  - Green line addition highlight: `bg-emerald-950/40 text-emerald-300 border-l-2 border-emerald-500`.
  - Red line deletion highlight: `bg-rose-950/40 text-rose-300 border-l-2 border-rose-500`.
  - Direct Action: `[Create GitHub PR]` and `[Download .patch]`.

### 5.4 Pre-Deployment Gatekeeper & Cryptographic Sign-Off Modal
When a deployment reaches `BLOCKED` or `AWAITING_APPROVAL`:

```text
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ 🛡️ Pre-Deployment Gatekeeper: Authorization Required                                 │
├──────────────────────────────────────────────────────────────────────────────────────┤
│ Artifact Digest:  sha256:7f83b1657ff1fc53b92dc18148a1d65dfc2d4b1fa3d677284addd2001   │
│ Target Revision:  commit e4b819f (branch: main)                                      │
│ Test Results:     ✓ 24 tests passed cleanly (post-remediation attempt #2)            │
│ Security Audit:   ✓ 0 critical vulnerabilities detected                              │
├──────────────────────────────────────────────────────────────────────────────────────┤
│ [ Cancel Pipeline ]                                           [ Approve & Deploy ➔ ] │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

- **Features**:
  - Displays immutable cryptographic SHA-256 digest with instant one-click copy.
  - Checkbox checklist confirming test pass status and clean AST audit.
  - Primary button `Approve & Deploy` (Emerald green).
  - Secondary button `Cancel Pipeline` (Outline zinc).

### 5.5 Secrets Vault & Environment Variables (`/settings`)
- **Key-Value Grid**:
  - Key column: Monospace text, auto-uppercased (`DATABASE_URL`, `JWT_SECRET`).
  - Value column: Obfuscated by default (`••••••••••••••••`) with toggle reveal eye icon.
  - Environment pills: `Production`, `Preview`, `Development`.
  - Bulk Import: "Paste .env contents" slide-over drawer that automatically parses and populates rows.

---

## 6. Micro-Interactions & State Feedback

### 6.1 Empty & Loading States
- **Skeleton Loaders**: Use exact-dimension rectangles matching target text and buttons (`bg-zinc-800/40 animate-pulse rounded`).
- **No Layout Shift**: Tab heights and container headers remain fixed during data fetches.
- **Empty States**: Minimalist layout with an outline icon, short explanatory text, and single primary action (e.g. `[Import Repository]`).

### 6.2 Toast Notifications
- Standardized using `sonner` or Radix Toast.
- Placed bottom-right (`bottom-4 right-4`).
- Automatic dismissal after 4 seconds; stays sticky if an error requires user intervention.

### 6.3 Keyboard Shortcuts
- `⌘K` / `Ctrl+K`: Open Command Palette (jump to project, search deployments).
- `Esc`: Close open modals, diff drawers, or clear log search.
- `L`: Jump focus to Log search input.
- `D`: Toggle between Unified and Split diff mode.

---

## 7. Refactoring Roadmap (Eliminating "AI Gimmicks")

| Component / File | Current Issue | Real-World Replacement |
| :--- | :--- | :--- |
| `apps/web/components/ui/liquid-chrome.tsx` | WebGL canvas animation that wastes GPU cycles and looks like an AI art demo. | **Delete completely.** Use clean solid surfaces (`bg-zinc-950`, `border-zinc-800`). |
| `apps/web/app/globals.css` | Imports arcade font `Press Start 2P`. | **Remove import.** Use `Geist Sans` or `Inter` for UI, and `JetBrains Mono` for code. |
| `apps/web/components/remediation/RemediationAgentView.tsx` | Neon glowing borders and ambiguous "AI thinking" cards. | Replace with structured **Git Diff Studio** showing file trees, diff chunks, and PR creation actions. |
| `apps/web/lib/projectStorage.ts` | LocalStorage mock delays (`setTimeout`) simulating fake progress. | Replace with typed **`useDeploymentStream` SSE hook** bound to real backend WebSocket/SSE stream. |

---

## 8. Frontend Engineering Verification Checklist

- [ ] All pages use `bg-zinc-950` / `bg-zinc-900` surface palette without glowing neon gradients.
- [ ] Font imports for `Press Start 2P` removed from `globals.css`.
- [ ] Log stream handles 5,000 lines at 60 FPS without DOM freeze.
- [ ] SHA-256 hashes render with monospace font and copy-to-clipboard button.
- [ ] Git diff viewer displays additions in green and deletions in red with chunk headers.
- [ ] Environment secrets remain masked unless explicitly toggled by user.
- [ ] All interactive buttons and inputs have visible focus states (`focus-visible:ring-1 focus-visible:ring-zinc-400`).

