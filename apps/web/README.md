# AgentCloud Web App (`apps/web`)

The AgentCloud Web App is the primary Next.js web application for the AgentCloud platform. It provides developers and teams with a user experience for project organization, repository setup, automated deployment pipeline configuration, container environment settings, and platform overview.

---

## Features

- **Project Dashboard (`/projects`)**: Overview of active projects, repositories, status indicators, and quick actions.
- **Project Creation Wizard (`/projects/new`)**: Step-by-step workflow to configure project details, choose project templates, and link GitHub repositories.
- **Project Overview & Monitoring (`/projects/[id]`)**: Detailed tabs for live deployment status, logs, automated remediation fixes, test runs, and pipeline stages.
- **Environment & Project Settings (`/projects/[id]/settings`)**: Configure environment variables, runtime secrets, branch policies, and deployment rules.
- **Platform Overview & About (`/about`, `/`)**: Modern landing page showcasing AgentCloud architecture, capabilities, and team.
- **Local Persistence & API Sync**: Client-side localStorage persistence layer (`lib/projectStorage.ts`, `lib/projects.ts`) bridging backend services.

---

## Tech Stack

- **Framework**: [Next.js 15](https://nextjs.org/) (App Router, React 19)
- **Styling**: Tailwind CSS & Vanilla CSS modules (`globals.css`)
- **Icons**: Lucide React
- **Language**: TypeScript (strict configuration)
- **Tooling**: ESLint, PostCSS

---

## Directory Structure

```text
apps/web/
├── app/
│   ├── about/                    # Platform mission & architecture showcase
│   ├── projects/
│   │   ├── [id]/
│   │   │   ├── page.tsx          # Project details container
│   │   │   ├── ProjectOverviewClient.tsx # Interactive pipeline & metrics tabs
│   │   │   └── settings/         # Project & environment configuration
│   │   ├── new/                  # New project creation flow
│   │   └── page.tsx              # Projects list & dashboard
│   ├── globals.css               # Global theme styling
│   ├── layout.tsx                # App root layout with Navigation & Sidebar
│   └── page.tsx                  # Landing page & quick access
├── components/
│   └── layout/
│       └── Sidebar.tsx           # Global responsive navigation sidebar
├── lib/
│   ├── projects.ts               # Project data types & mock seed data
│   └── projectStorage.ts         # LocalStorage persistence & sync utilities
├── public/                       # Static branding and assets
├── next.config.ts                # Next.js build configuration
└── package.json                  # Dependencies & scripts
```

---

## Getting Started

### Prerequisites

Node.js 18+ and `npm` or `pnpm` installed.

### Installation & Running Locally

1. Navigate to the web app directory:
   ```bash
   cd apps/web
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Start the Next.js development server:
   ```bash
   npm run dev
   ```

4. Open [http://localhost:3000](http://localhost:3000) in your browser.

### Available Scripts

| Command | Action |
|---------|--------|
| `npm run dev` | Run development server on port 3000 |
| `npm run build` | Build optimized production bundle |
| `npm run start` | Start production server |
| `npm run lint` | Run Next.js and ESLint code checks |
