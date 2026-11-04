"use client";

import React from "react";
import Link from "next/link";
import { Sparkles, CheckCircle2, ArrowRight, ArrowLeft, GitCompare, RefreshCw } from "lucide-react";
import RemediationLoopGraphic from "@/components/graphics/RemediationLoopGraphic";

export default function RemediationFeaturePage() {
  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="rounded-xl border border-zinc-800 bg-[#121215] p-6 sm:p-8">
        <div className="flex items-center gap-2 font-mono text-xs text-purple-400">
          <Sparkles className="h-4 w-4" />
          <span>PHASE 03 • AUTONOMOUS REPAIR LOOP</span>
        </div>
        <h1 className="mt-3 text-2xl font-bold tracking-tight text-white sm:text-3xl">
          Autonomous AI Remediation
        </h1>
        <p className="mt-2 text-sm leading-relaxed text-zinc-400 max-w-2xl">
          When build or test failures occur in the sandbox, AgentCloud enters an iterative repair loop (up to 3 attempts). It analyzes compiler errors and test tracebacks, synthesizes a minimal patch diff, and automatically tests the fix before human sign-off.
        </p>

        {/* Live Vector Graphic Demonstration */}
        <div className="mt-6 pt-6 border-t border-zinc-800/80">
          <RemediationLoopGraphic />
        </div>
      </div>

      {/* Technical Specifications Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="rounded-xl border border-zinc-800 bg-[#121215] p-6">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <RefreshCw className="h-4 w-4 text-purple-400" />
            <span>3-Attempt Closed-Loop Convergence</span>
          </h2>
          <p className="mt-2 text-xs leading-relaxed text-zinc-400">
            Fix synthesis is constrained to a 3-cycle convergence budget. If a patch fails verification, the traceback feeds into the subsequent iteration context for error triangulation.
          </p>
          <ul className="mt-4 space-y-2 text-xs text-zinc-300">
            <li className="flex items-center gap-2">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              <span>Fixes Dockerfile entrypoints & missing build packages</span>
            </li>
            <li className="flex items-center gap-2">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              <span>Corrects port and environment variable discrepancies</span>
            </li>
            <li className="flex items-center gap-2">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              <span>Zero-hallucination guardrails: test-runner verified only</span>
            </li>
          </ul>
        </div>

        <div className="rounded-xl border border-zinc-800 bg-[#121215] p-6">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <GitCompare className="h-4 w-4 text-purple-400" />
            <span>Git Diff Studio Integration</span>
          </h2>
          <p className="mt-2 text-xs leading-relaxed text-zinc-400">
            All synthesized changes are formatted as standard Git patch diffs. Developers can review unified or split side-by-side diffs, inspect line-by-line alterations, or open a GitHub PR directly.
          </p>
          <div className="mt-4 rounded-lg border border-zinc-800 bg-[#09090b] p-3 font-mono text-[11px] text-zinc-400">
            <p className="text-zinc-500">--- a/Dockerfile</p>
            <p className="text-zinc-500">+++ b/Dockerfile</p>
            <p className="text-red-400">- EXPOSE 3000</p>
            <p className="text-emerald-400">+ EXPOSE 8000</p>
            <p className="text-emerald-400">+ CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]</p>
          </div>
        </div>
      </div>

      {/* Pager Navigation */}
      <div className="flex items-center justify-between rounded-xl border border-zinc-800 bg-[#121215] p-5">
        <Link
          href="/features/sandbox"
          className="inline-flex items-center gap-1.5 rounded-md border border-zinc-800 bg-zinc-900 px-3.5 py-2 text-xs font-medium text-zinc-300 transition-colors hover:text-white hover:border-zinc-700"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          <span>02. Sandboxes</span>
        </Link>
        <Link
          href="/features/gatekeeper"
          className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-4 py-2 text-xs font-semibold text-zinc-950 transition-colors hover:bg-white"
        >
          <span>04. Gatekeeper</span>
          <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </div>
    </div>
  );
}
