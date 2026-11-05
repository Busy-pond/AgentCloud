"use client";

import React from "react";
import Link from "next/link";
import { Activity, ArrowLeft } from "lucide-react";
import Navbar from "@/components/layout/Navbar";
import ServerObservabilityDashboard from "@/components/observability/ServerObservabilityDashboard";

export default function MetricsPage() {
  return (
    <main className="min-h-screen bg-[#09090b] text-zinc-100">
      <Navbar />

      <div className="mx-auto max-w-[1440px] px-4 py-6 sm:px-6">
        {/* Header */}
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-zinc-800 pb-5 mb-6">
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-zinc-100 flex items-center gap-2">
              <Activity className="h-5 w-5 text-cyan-400" />
              Observability & Real-Time Telemetry
            </h1>
            <p className="mt-1 text-xs text-zinc-400">
              Host hardware allocation, multi-component container monitoring, and isolated process inspection.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Link
              href="/admin"
              className="inline-flex h-8 items-center rounded-md border border-zinc-800 bg-[#121215] px-3 text-xs text-zinc-300 hover:border-zinc-700 hover:text-white"
            >
              Platform Admin
            </Link>
            <Link
              href="/projects"
              className="inline-flex h-8 items-center gap-1.5 rounded-md border border-zinc-800 bg-[#121215] px-3 text-xs text-zinc-300 hover:border-zinc-700 hover:text-white"
            >
              <ArrowLeft className="h-3 w-3" />
              <span>Projects</span>
            </Link>
          </div>
        </div>

        {/* Dashboard Content */}
        <ServerObservabilityDashboard />
      </div>
    </main>
  );
}

