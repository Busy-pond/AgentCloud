"use client";

import Link from "next/link";
import {
  ArrowRight,
  FolderGit2,
  Terminal,
  Sparkles,
  ShieldCheck,
  CheckCircle2,
  GitCommit,
  Activity,
} from "lucide-react";
import Navbar from "@/components/layout/Navbar";
import StatusBadge from "@/components/ui/StatusBadge";

const capabilities = [
  {
    code: "01",
    icon: FolderGit2,
    title: "AST & Dependency Scanner",
    description:
      "Deep inspection of Python, Node.js, and Docker configurations to detect port mismatches, missing Dockerfiles, and environment secrets.",
  },
  {
    code: "02",
    icon: Terminal,
    title: "Isolated Ephemeral Sandboxes",
    description:
      "Every revision builds and executes smoke tests inside resource-capped Docker containers with live ANSI stdout/stderr streaming.",
  },
  {
    code: "03",
    icon: Sparkles,
    title: "Autonomous AI Remediation",
    description:
      "Iterative repair loop (up to 3 attempts) synthesizes minimal diffs and verifies fixes against the test runner before human sign-off.",
  },
  {
    code: "04",
    icon: ShieldCheck,
    title: "Cryptographic Gatekeeper",
    description:
      "Pre-deployment authorization locks onto verified SHA-256 artifact digests to guarantee zero divergence between test and production.",
  },
];

export default function HomePage() {
  return (
    <main className="min-h-screen bg-[#09090b] text-zinc-100">
      <Navbar />

      <div className="mx-auto max-w-[1440px] px-4 sm:px-6">
        {/* Hero Section */}
        <section className="grid items-center gap-10 border-b border-zinc-800 py-14 lg:grid-cols-12 lg:py-20">
          <div className="lg:col-span-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-zinc-800 bg-[#121215] px-3 py-1 font-mono text-[11px] text-zinc-300">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              <span>AUTONOMOUS CLOUD ORCHESTRATION ENGINE</span>
            </div>

            <h1 className="mt-5 text-3xl font-semibold tracking-tight text-zinc-100 sm:text-4xl lg:text-[42px] lg:leading-[1.15]">
              Scan, sandbox-test, and remediate deployments in one console.
            </h1>

            <p className="mt-4 max-w-xl text-sm leading-relaxed text-zinc-400">
              Connect any GitHub repository. AgentCloud provisions an isolated Docker sandbox, runs deep readiness inspections, generates verified patches for build defects, and deploys SHA-256 signed containers.
            </p>

            <div className="mt-7 flex flex-wrap items-center gap-3">
              <Link
                href="/projects"
                className="inline-flex h-9 items-center gap-2 rounded-md bg-zinc-100 px-4 text-xs font-semibold text-zinc-950 transition-colors hover:bg-white"
              >
                <span>Open Projects Cockpit</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>

              <Link
                href="/projects/new"
                className="inline-flex h-9 items-center gap-2 rounded-md border border-zinc-800 bg-[#121215] px-4 text-xs font-medium text-zinc-200 transition-colors hover:border-zinc-700 hover:bg-zinc-900"
              >
                <span>Import Repository</span>
              </Link>
            </div>

            <div className="mt-7 flex flex-wrap items-center gap-5 font-mono text-xs text-zinc-400">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" />
                <span>16-State OCC Pipeline</span>
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" />
                <span>Real-Time SSE Logs</span>
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" />
                <span>SHA-256 Gatekeeper</span>
              </span>
            </div>
          </div>

          {/* High-Density Console Preview */}
          <div className="lg:col-span-6">
            <div className="overflow-hidden rounded-lg border border-zinc-800 bg-[#121215] shadow-2xl">
              <div className="flex items-center justify-between border-b border-zinc-800 bg-[#0c0c0e] px-4 py-2.5 text-xs">
                <div className="flex items-center gap-2 font-mono text-zinc-300">
                  <Terminal className="h-3.5 w-3.5 text-zinc-400" />
                  <span>agentcloud/fastapi-gateway</span>
                  <span className="rounded border border-zinc-800 bg-zinc-900 px-1.5 py-0.5 text-[10px] text-zinc-400">
                    <GitCommit className="mr-1 inline h-2.5 w-2.5" />
                    e4b819f
                  </span>
                </div>
                <StatusBadge state="RUNNING" size="sm" />
              </div>

              <div className="divide-y divide-zinc-800/80 p-4 font-mono text-xs">
                <div className="grid grid-cols-4 gap-2 pb-3">
                  <div className="rounded border border-zinc-800 bg-[#09090b] p-2.5">
                    <span className="text-[10px] text-zinc-500">1. SCAN</span>
                    <p className="mt-1 font-semibold text-emerald-400">
                      ✓ Ready
                    </p>
                  </div>
                  <div className="rounded border border-zinc-800 bg-[#09090b] p-2.5">
                    <span className="text-[10px] text-zinc-500">2. SANDBOX</span>
                    <p className="mt-1 font-semibold text-emerald-400">
                      ✓ 24 Passed
                    </p>
                  </div>
                  <div className="rounded border border-zinc-800 bg-[#09090b] p-2.5">
                    <span className="text-[10px] text-zinc-500">3. AI PATCH</span>
                    <p className="mt-1 font-semibold text-purple-400">
                      +18 / -2
                    </p>
                  </div>
                  <div className="rounded border border-zinc-800 bg-[#09090b] p-2.5">
                    <span className="text-[10px] text-zinc-500">4. INGRESS</span>
                    <p className="mt-1 font-semibold text-emerald-400">
                      200 OK (12ms)
                    </p>
                  </div>
                </div>

                <div className="space-y-1.5 pt-3 text-[11px] text-zinc-300">
                  <div className="flex gap-2">
                    <span className="text-zinc-500">14:02:18</span>
                    <span className="text-blue-400">INFO</span>
                    <span>Detected FastAPI + PostgreSQL 16 stack</span>
                  </div>
                  <div className="flex gap-2">
                    <span className="text-zinc-500">14:02:21</span>
                    <span className="text-purple-400">PATCH</span>
                    <span>Synthesized multi-stage Dockerfile & non-root user</span>
                  </div>
                  <div className="flex gap-2">
                    <span className="text-zinc-500">14:02:26</span>
                    <span className="text-emerald-400">PASS</span>
                    <span>Sandbox health probe verified on 0.0.0.0:8000</span>
                  </div>
                  <div className="flex gap-2">
                    <span className="text-zinc-500">14:02:29</span>
                    <span className="text-emerald-400">LIVE</span>
                    <span>Signed digest sha256:7f83b165 deployed to production</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Core Platform Capabilities */}
        <section className="py-14">
          <div className="flex items-center justify-between border-b border-zinc-800 pb-4">
            <div>
              <h2 className="text-lg font-semibold text-zinc-100">
                Production Engineering Architecture
              </h2>
              <p className="text-xs text-zinc-400">
                Built for deterministic builds, transparent code diffs, and strict container isolation.
              </p>
            </div>
            <Link
              href="/about"
              className="font-mono text-xs text-zinc-400 hover:text-zinc-100"
            >
              Read System Specs →
            </Link>
          </div>

          <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {capabilities.map((cap) => {
              const Icon = cap.icon;
              return (
                <div
                  key={cap.code}
                  className="flex flex-col justify-between rounded-lg border border-zinc-800 bg-[#121215] p-4 transition-colors hover:border-zinc-700"
                >
                  <div>
                    <div className="flex items-center justify-between">
                      <span className="flex h-8 w-8 items-center justify-center rounded border border-zinc-700 bg-zinc-900 text-zinc-200">
                        <Icon className="h-4 w-4" />
                      </span>
                      <span className="font-mono text-[11px] text-zinc-500">
                        {cap.code}
                      </span>
                    </div>
                    <h3 className="mt-4 text-sm font-semibold text-zinc-100">
                      {cap.title}
                    </h3>
                    <p className="mt-1.5 text-xs leading-relaxed text-zinc-400">
                      {cap.description}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* Footer */}
        <footer className="flex flex-wrap items-center justify-between gap-4 border-t border-zinc-800 py-6 text-xs text-zinc-500">
          <div className="flex items-center gap-2 font-mono text-zinc-300">
            <Activity className="h-3.5 w-3.5 text-emerald-500" />
            <span>AgentCloud Control Plane v2.0</span>
          </div>
          <div className="flex items-center gap-4">
            <Link href="/projects" className="hover:text-zinc-200">
              Projects
            </Link>
            <Link href="/admin" className="hover:text-zinc-200">
              Admin Telemetry
            </Link>
            <Link href="/about" className="hover:text-zinc-200">
              Architecture
            </Link>
            <Link href="/login" className="hover:text-zinc-200">
              Sign In
            </Link>
          </div>
        </footer>
      </div>
    </main>
  );
}
