"use client";

import React from "react";
import Link from "next/link";
import { Terminal, CheckCircle2, ArrowRight, ArrowLeft, Cpu, Activity } from "lucide-react";
import SandboxEnclaveGraphic from "@/components/graphics/SandboxEnclaveGraphic";

export default function SandboxFeaturePage() {
  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="rounded-xl border border-zinc-800 bg-[#121215] p-6 sm:p-8">
        <div className="flex items-center gap-2 font-mono text-xs text-blue-400">
          <Terminal className="h-4 w-4" />
          <span>PHASE 02 • EPHEMERAL DOCKER RUNTIME</span>
        </div>
        <h1 className="mt-3 text-2xl font-bold tracking-tight text-white sm:text-3xl">
          Isolated Ephemeral Sandboxes
        </h1>
        <p className="mt-2 text-sm leading-relaxed text-zinc-400 max-w-2xl">
          Every Git revision is spun up in an isolated, resource-capped Docker container. AgentCloud runs automated unit and integration smoke tests while multiplexing live ANSI stdout and stderr streams over real-time Server-Sent Events.
        </p>

        {/* Live Vector Graphic Demonstration */}
        <div className="mt-6 pt-6 border-t border-zinc-800/80">
          <SandboxEnclaveGraphic />
        </div>
      </div>

      {/* Technical Specifications Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="rounded-xl border border-zinc-800 bg-[#121215] p-6">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <Cpu className="h-4 w-4 text-blue-400" />
            <span>Strict Resource Limits & Isolation</span>
          </h2>
          <p className="mt-2 text-xs leading-relaxed text-zinc-400">
            Enforces strict memory caps (e.g. 512MB default), 1.0 vCPU throttles, non-root user execution, and ephemeral networking to protect host nodes against runaway builds or fork-bombs.
          </p>
          <ul className="mt-4 space-y-2 text-xs text-zinc-300">
            <li className="flex items-center gap-2">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              <span>Cgroup-enforced memory & CPU limits</span>
            </li>
            <li className="flex items-center gap-2">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              <span>Automatic container teardown upon completion</span>
            </li>
            <li className="flex items-center gap-2">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              <span>Full read-only root filesystems with isolated tmpfs</span>
            </li>
          </ul>
        </div>

        <div className="rounded-xl border border-zinc-800 bg-[#121215] p-6">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <Activity className="h-4 w-4 text-blue-400" />
            <span>High-Throughput ANSI Telemetry</span>
          </h2>
          <p className="mt-2 text-xs leading-relaxed text-zinc-400">
            Raw terminal streams are piped to Redis Pub/Sub channels and streamed to the web frontend using Server-Sent Events with sub-50ms latency.
          </p>
          <div className="mt-4 rounded-lg border border-zinc-800 bg-[#09090b] p-3 font-mono text-[11px] text-zinc-400">
            <p className="text-zinc-500">pytest -v --maxfail=1</p>
            <p className="text-emerald-400">test_api_health.py::test_status PASSED [ 50%]</p>
            <p className="text-emerald-400">test_api_health.py::test_ready PASSED [100%]</p>
            <p className="text-blue-400">=== 24 passed in 0.42s ===</p>
          </div>
        </div>
      </div>

      {/* Pager Navigation */}
      <div className="flex items-center justify-between rounded-xl border border-zinc-800 bg-[#121215] p-5">
        <Link
          href="/features/scanner"
          className="inline-flex items-center gap-1.5 rounded-md border border-zinc-800 bg-zinc-900 px-3.5 py-2 text-xs font-medium text-zinc-300 transition-colors hover:text-white hover:border-zinc-700"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          <span>01. AST Scanner</span>
        </Link>
        <Link
          href="/features/remediation"
          className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-4 py-2 text-xs font-semibold text-zinc-950 transition-colors hover:bg-white"
        >
          <span>03. AI Remediation</span>
          <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </div>
    </div>
  );
}

