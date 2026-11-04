"use client";

import React from "react";
import Link from "next/link";
import { FolderGit2, CheckCircle2, ArrowRight, Terminal, Layers } from "lucide-react";
import AstScannerGraphic from "@/components/graphics/AstScannerGraphic";

export default function ScannerFeaturePage() {
  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="rounded-xl border border-zinc-800 bg-[#121215] p-6 sm:p-8">
        <div className="flex items-center gap-2 font-mono text-xs text-cyan-400">
          <FolderGit2 className="h-4 w-4" />
          <span>PHASE 01 • INGESTION & STATIC ANALYSIS</span>
        </div>
        <h1 className="mt-3 text-2xl font-bold tracking-tight text-white sm:text-3xl">
          AST & Dependency Scanner
        </h1>
        <p className="mt-2 text-sm leading-relaxed text-zinc-400 max-w-2xl">
          AgentCloud performs deep static analysis of your repository's Abstract Syntax Tree (AST), parsing framework configs, exposed service ports, database connection requirements, and secret tokens before provisioning any compute.
        </p>

        {/* Live Vector Graphic Demonstration */}
        <div className="mt-6 pt-6 border-t border-zinc-800/80">
          <AstScannerGraphic />
        </div>
      </div>

      {/* Technical Specifications Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="rounded-xl border border-zinc-800 bg-[#121215] p-6">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <Layers className="h-4 w-4 text-cyan-400" />
            <span>Automatic Framework Detection</span>
          </h2>
          <p className="mt-2 text-xs leading-relaxed text-zinc-400">
            Parses language-specific dependency manifests (`pyproject.toml`, `package.json`, `requirements.txt`, `go.mod`) to resolve framework runtimes: FastAPI, Next.js, Express, Flask, Gin, and Spring Boot.
          </p>
          <ul className="mt-4 space-y-2 text-xs text-zinc-300">
            <li className="flex items-center gap-2">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              <span>Detects entrypoint scripts (`main.py`, `server.ts`)</span>
            </li>
            <li className="flex items-center gap-2">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              <span>Resolves port mismatches (e.g. 8000 vs 3000 vs 8080)</span>
            </li>
            <li className="flex items-center gap-2">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              <span>Flags missing base container files (`Dockerfile`, `.dockerignore`)</span>
            </li>
          </ul>
        </div>

        <div className="rounded-xl border border-zinc-800 bg-[#121215] p-6">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <Terminal className="h-4 w-4 text-cyan-400" />
            <span>Secret & Environment Verification</span>
          </h2>
          <p className="mt-2 text-xs leading-relaxed text-zinc-400">
            Cross-references `os.environ` and `process.env` lookups against declared environment keys to prevent runtime crash-loops prior to sandbox provisioning.
          </p>
          <div className="mt-4 rounded-lg border border-zinc-800 bg-[#09090b] p-3 font-mono text-[11px] text-zinc-400">
            <span className="text-zinc-500">// Sample Inspection Telemetry</span>
            <p className="mt-1 text-cyan-400">found_ports: [8000]</p>
            <p className="text-emerald-400">db_required: "postgresql"</p>
            <p className="text-zinc-300">secrets_audit: 3 required, 3 provided</p>
          </div>
        </div>
      </div>

      {/* Next Step Pipeline Navigation */}
      <div className="flex items-center justify-between rounded-xl border border-zinc-800 bg-[#121215] p-5">
        <div>
          <span className="font-mono text-[10px] uppercase text-zinc-500">Next Pipeline Stage</span>
          <p className="text-sm font-semibold text-white">02. Isolated Ephemeral Sandboxes</p>
        </div>
        <Link
          href="/features/sandbox"
          className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-4 py-2 text-xs font-semibold text-zinc-950 transition-colors hover:bg-white"
        >
          <span>Explore Sandboxes</span>
          <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </div>
    </div>
  );
}

