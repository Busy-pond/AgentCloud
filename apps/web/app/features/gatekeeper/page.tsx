"use client";

import React from "react";
import Link from "next/link";
import { ShieldCheck, CheckCircle2, ArrowRight, ArrowLeft, Lock, Globe } from "lucide-react";
import GatekeeperDigestGraphic from "@/components/graphics/GatekeeperDigestGraphic";

export default function GatekeeperFeaturePage() {
  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="rounded-xl border border-zinc-800 bg-[#121215] p-6 sm:p-8">
        <div className="flex items-center gap-2 font-mono text-xs text-emerald-400">
          <ShieldCheck className="h-4 w-4" />
          <span>PHASE 04 • CRYPTOGRAPHIC SIGN-OFF & INGRESS</span>
        </div>
        <h1 className="mt-3 text-2xl font-bold tracking-tight text-white sm:text-3xl">
          Cryptographic Gatekeeper
        </h1>
        <p className="mt-2 text-sm leading-relaxed text-zinc-400 max-w-2xl">
          Zero divergence between sandbox testing and live production. AgentCloud seals the verified container artifact under an immutable SHA-256 digest, enforcing human-in-the-loop sign-off before hot-reloading Traefik dynamic reverse proxy ingress routes.
        </p>

        {/* Live Vector Graphic Demonstration */}
        <div className="mt-6 pt-6 border-t border-zinc-800/80">
          <GatekeeperDigestGraphic />
        </div>
      </div>

      {/* Technical Specifications Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="rounded-xl border border-zinc-800 bg-[#121215] p-6">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <Lock className="h-4 w-4 text-emerald-400" />
            <span>Immutable SHA-256 Artifact Lock</span>
          </h2>
          <p className="mt-2 text-xs leading-relaxed text-zinc-400">
            Guarantees that the container promoted to production is bit-for-bit identical to the image that passed all sandbox tests, eliminating "works on sandbox, fails in prod" drifts.
          </p>
          <ul className="mt-4 space-y-2 text-xs text-zinc-300">
            <li className="flex items-center gap-2">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              <span>Pre-deployment cryptographic verification badge</span>
            </li>
            <li className="flex items-center gap-2">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              <span>Audit trail timestamped and persisted in PostgreSQL</span>
            </li>
            <li className="flex items-center gap-2">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              <span>One-click instant rollback to previous digest</span>
            </li>
          </ul>
        </div>

        <div className="rounded-xl border border-zinc-800 bg-[#121215] p-6">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <Globe className="h-4 w-4 text-emerald-400" />
            <span>Zero-Downtime Traefik Ingress</span>
          </h2>
          <p className="mt-2 text-xs leading-relaxed text-zinc-400">
            Dynamically generates Traefik HTTP router configurations, certificates, and path prefixes without restarting cluster services or dropping in-flight websocket connections.
          </p>
          <div className="mt-4 rounded-lg border border-zinc-800 bg-[#09090b] p-3 font-mono text-[11px] text-zinc-400">
            <p className="text-zinc-500">// Traefik Ingress Endpoint</p>
            <p className="text-cyan-400">rule: "Host(`fastapi-service.apps.localhost`)"</p>
            <p className="text-emerald-400">status: 200 OK (latency: 12ms)</p>
            <p className="text-zinc-300">tls: "enabled" (Strict-Transport-Security)</p>
          </div>
        </div>
      </div>

      {/* Pager Navigation & Final Launch CTA */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-zinc-800 bg-[#121215] p-5">
        <Link
          href="/features/remediation"
          className="inline-flex items-center gap-1.5 rounded-md border border-zinc-800 bg-zinc-900 px-3.5 py-2 text-xs font-medium text-zinc-300 transition-colors hover:text-white hover:border-zinc-700"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          <span>03. AI Remediation</span>
        </Link>
        <Link
          href="/signup"
          className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-4 py-2 text-xs font-semibold text-zinc-950 transition-colors hover:bg-white"
        >
          <span>Get Started Free</span>
          <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </div>
    </div>
  );
}

