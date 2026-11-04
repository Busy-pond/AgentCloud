"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  Sparkles,
  Terminal,
  Layers,
  Settings,
  ChevronRight,
} from "lucide-react";
import Navbar from "@/components/layout/Navbar";
import RemediationAgentView from "@/components/remediation/RemediationAgentView";
import { deploymentsApi } from "@/lib/api/deploymentsApi";
import {
  DeploymentRecord,
  RemediationChangesResponse,
  RemediationJobResult,
  RemediationJobStatus,
} from "@/lib/api/types";

function RemediationFixesContent() {
  const params = useParams<{ id: string }>();
  const id = params?.id || "agentcloud-demo";

  const [deployment, setDeployment] = useState<DeploymentRecord | null>(null);
  const [remediationStatus, setRemediationStatus] = useState<RemediationJobStatus | null>(null);
  const [remediationChanges, setRemediationChanges] = useState<RemediationChangesResponse | null>(null);
  const [remediationResult, setRemediationResult] = useState<RemediationJobResult | null>(null);
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    setLoading(true);
    try {
      try {
        const d = await deploymentsApi.getDeployment(id);
        setDeployment(d);
      } catch {
        // Fallback
      }

      try {
        const status = await deploymentsApi.getRemediationStatus(id);
        setRemediationStatus(status);
      } catch {
        // Fallback
      }

      try {
        const changes = await deploymentsApi.getRemediationChanges(id);
        setRemediationChanges(changes);
      } catch {
        // Fallback
      }

      try {
        const result = await deploymentsApi.getRemediationResult(id);
        setRemediationResult(result);
      } catch {
        // Fallback
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [id]);

  return (
    <main className="min-h-screen bg-[#090a0d] text-white">
      {/* Background Glow */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute left-1/2 top-0 h-[400px] w-[600px] -translate-x-1/2 rounded-full bg-cyan-500/[0.05] blur-[120px]" />
      </div>

      <div className="relative z-10 mx-auto max-w-[1440px] px-6 sm:px-10 lg:px-16">
        <Navbar />

        {/* Header Section */}
        <section className="pb-8 pt-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              {/* Breadcrumbs */}
              <div className="flex items-center gap-2 font-mono text-xs text-gray-400">
                <Link href="/projects" className="hover:text-white transition-colors">
                  Projects
                </Link>
                <ChevronRight className="h-3.5 w-3.5 text-gray-600" />
                <Link href={`/projects/${id}`} className="hover:text-white transition-colors">
                  {id}
                </Link>
                <ChevronRight className="h-3.5 w-3.5 text-gray-600" />
                <span className="text-cyan-400">AI Remediation & Diff Review</span>
              </div>

              <div className="mt-2 flex items-center gap-3">
                <h1 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
                  Remediation & Human-in-the-Loop Gate
                </h1>
              </div>
              <p className="mt-1 text-sm text-gray-400">
                Inspect AI-synthesized patches, review tool executions, and authorize or reject modifications before build.
              </p>
            </div>
          </div>

          {/* Navigation Tabs */}
          <div className="mt-8 flex flex-wrap items-center gap-2 border-b border-white/[0.08] pb-1">
            <Link
              href={`/projects/${id}`}
              className="flex items-center gap-2 rounded-t-xl px-4 py-2.5 text-xs font-medium text-gray-400 transition-colors hover:bg-white/[0.02] hover:text-white"
            >
              <Layers className="h-4 w-4 text-cyan-400" />
              <span>Overview & Scanner</span>
            </Link>

            <Link
              href={`/projects/${id}/deploy`}
              className="flex items-center gap-2 rounded-t-xl px-4 py-2.5 text-xs font-medium text-gray-400 transition-colors hover:bg-white/[0.02] hover:text-white"
            >
              <Terminal className="h-4 w-4 text-indigo-400" />
              <span>Pipeline & Sandbox Tester</span>
            </Link>

            <Link
              href={`/projects/${id}/fixes`}
              className="flex items-center gap-2 rounded-t-xl border-b-2 border-cyan-400 bg-white/[0.04] px-4 py-2.5 text-xs font-semibold text-white shadow-sm"
            >
              <Sparkles className="h-4 w-4 text-amber-400" />
              <span>Remediation Agent & Diff</span>
            </Link>

            <Link
              href={`/projects/${id}/settings`}
              className="flex items-center gap-2 rounded-t-xl px-4 py-2.5 text-xs font-medium text-gray-400 transition-colors hover:bg-white/[0.02] hover:text-white"
            >
              <Settings className="h-4 w-4 text-gray-400" />
              <span>Settings & Secrets</span>
            </Link>
          </div>
        </section>

        {/* Remediation Agent View */}
        <section className="pb-20">
          <RemediationAgentView
            deploymentId={id}
            pipelineState={deployment?.state || "AWAITING_APPROVAL"}
            remediationStatus={remediationStatus}
            remediationChanges={remediationChanges}
            remediationResult={remediationResult}
            onActionComplete={loadData}
          />
        </section>
      </div>
    </main>
  );
}

export default function RemediationFixesPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#090a0d] p-8 text-white">Loading remediation...</div>}>
      <RemediationFixesContent />
    </Suspense>
  );
}
