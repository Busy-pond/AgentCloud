"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { motion } from "motion/react";
import {
  Terminal,
  Layers,
  Sparkles,
  Settings,
  ChevronRight,
  RotateCw,
  XCircle,
  Radio,
  CheckCircle2,
} from "lucide-react";
import Navbar from "@/components/layout/Navbar";
import SandboxTesterView from "@/components/sandbox/SandboxTesterView";
import FinalDeploymentView from "@/components/deployment/FinalDeploymentView";
import { useDeploymentStream } from "@/lib/hooks/useDeploymentStream";
import { deploymentsApi } from "@/lib/api/deploymentsApi";
import { DeploymentRecord, DeploymentState } from "@/lib/api/types";

const PIPELINE_STAGES: Array<{ key: DeploymentState; label: string }> = [
  { key: "QUEUED", label: "Queued" },
  { key: "SCANNING", label: "Repository Scan" },
  { key: "SANDBOX_PROVISIONING", label: "Sandbox Provision" },
  { key: "TESTING", label: "Automated Tests" },
  { key: "REMEDIATING", label: "AI Remediation" },
  { key: "PASSED", label: "Verification Passed" },
  { key: "DEPLOYING", label: "Traefik Ingress" },
  { key: "RUNNING", label: "Live Production" },
];

function DeployPipelineContent() {
  const params = useParams<{ id: string }>();
  const id = params?.id || "agentcloud-demo";

  const [deployment, setDeployment] = useState<DeploymentRecord | null>(null);

  // Real-time SSE stream hook
  const {
    connectionStatus,
    state: streamState,
    logs,
    rawLogs,
    error: streamError,
    reconnect,
  } = useDeploymentStream(id, "RUNNING");

  const activeState = streamState || deployment?.state || "RUNNING";

  const loadDeployment = async () => {
    try {
      const d = await deploymentsApi.getDeployment(id);
      setDeployment(d);
    } catch {
      // Fallback deployment data
      setDeployment({
        id,
        repository: { full_name: "agentcloud/fastapi-service" },
        state: "RUNNING",
        version: 1,
        slug: "fastapi-service",
        url: "http://fastapi-service.apps.localhost:8080",
      });
    }
  };

  useEffect(() => {
    loadDeployment();
  }, [id]);

  const handleCancel = async () => {
    if (!confirm("Are you sure you want to cancel the in-flight deployment?")) return;
    try {
      await deploymentsApi.cancel(id);
      alert("Deployment cancellation requested.");
    } catch (err: unknown) {
      alert(`Cancel failed: ${err instanceof Error ? err.message : String(err)}`);
    }
  };

  const handleRedeploy = async () => {
    try {
      await deploymentsApi.redeploy(id);
      alert("Redeployment initiated.");
      loadDeployment();
    } catch (err: unknown) {
      alert(`Redeploy failed: ${err instanceof Error ? err.message : String(err)}`);
    }
  };

  const getStepStatus = (stepKey: DeploymentState) => {
    const order = PIPELINE_STAGES.map((s) => s.key);
    const currentIndex = order.indexOf(activeState as any);
    const stepIndex = order.indexOf(stepKey);

    if (activeState === "RUNNING") return "completed";
    if (activeState === "FAILED" || activeState === "ERROR") {
      if (stepIndex === currentIndex) return "failed";
      if (stepIndex < currentIndex) return "completed";
      return "pending";
    }

    if (stepIndex < currentIndex) return "completed";
    if (stepIndex === currentIndex) return "active";
    return "pending";
  };

  return (
    <main className="min-h-screen bg-[#090a0d] text-white">
      {/* Background Glow */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute left-1/2 top-0 h-[400px] w-[600px] -translate-x-1/2 rounded-full bg-cyan-500/[0.05] blur-[120px]" />
      </div>

      <div className="relative z-10 mx-auto max-w-[1440px] px-6 sm:px-10 lg:px-16">
        <Navbar />

        {/* Header Bar */}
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
                <span className="text-cyan-400">Deployment Pipeline</span>
              </div>

              <div className="mt-2 flex items-center gap-3">
                <h1 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
                  Deployment Cockpit
                </h1>
                <span className="flex items-center gap-1.5 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-0.5 text-xs text-cyan-300">
                  <Radio className={`h-3 w-3 ${connectionStatus === "connected" ? "text-emerald-400 animate-pulse" : "text-gray-400"}`} />
                  SSE Stream: {connectionStatus}
                </span>
              </div>
            </div>

            {/* Actions */}
            <div className="flex items-center gap-3">
              <button
                onClick={handleRedeploy}
                className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/[0.04] px-4 py-2 text-xs font-medium text-gray-300 hover:bg-white/10 hover:text-white"
              >
                <RotateCw className="h-3.5 w-3.5" />
                Trigger Redeploy
              </button>

              <button
                onClick={handleCancel}
                className="inline-flex items-center gap-1.5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-2 text-xs font-medium text-rose-300 hover:bg-rose-500/20"
              >
                <XCircle className="h-3.5 w-3.5" />
                Cancel Pipeline
              </button>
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
              className="flex items-center gap-2 rounded-t-xl border-b-2 border-cyan-400 bg-white/[0.04] px-4 py-2.5 text-xs font-semibold text-white shadow-sm"
            >
              <Terminal className="h-4 w-4 text-indigo-400" />
              <span>Pipeline & Sandbox Tester</span>
            </Link>

            <Link
              href={`/projects/${id}/fixes`}
              className="flex items-center gap-2 rounded-t-xl px-4 py-2.5 text-xs font-medium text-gray-400 transition-colors hover:bg-white/[0.02] hover:text-white"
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

        {/* Pipeline Stepper with Spring Physics */}
        <section className="mb-8 overflow-hidden rounded-2xl border border-white/[0.08] bg-[#101319] p-6">
          <div className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-6">
            Autonomous Pipeline Progress
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-8">
            {PIPELINE_STAGES.map((stage, idx) => {
              const status = getStepStatus(stage.key);

              return (
                <motion.div
                  key={stage.key}
                  layout
                  className={`relative flex flex-col items-center rounded-xl border p-3 text-center transition-all ${
                    status === "completed"
                      ? "border-emerald-500/30 bg-emerald-950/20 text-emerald-300"
                      : status === "active"
                      ? "border-cyan-500/60 bg-cyan-950/30 text-white shadow-lg shadow-cyan-950/40"
                      : status === "failed"
                      ? "border-rose-500/40 bg-rose-950/30 text-rose-300"
                      : "border-white/[0.05] bg-[#0c0e14] text-gray-500"
                  }`}
                >
                  {status === "active" && (
                    <motion.div
                      layoutId="activeGlow"
                      className="pointer-events-none absolute -inset-0.5 rounded-xl border border-cyan-400/50"
                      animate={{ opacity: [0.4, 0.9, 0.4] }}
                      transition={{ repeat: Infinity, duration: 1.8 }}
                    />
                  )}

                  <div className="flex h-7 w-7 items-center justify-center rounded-full text-xs font-bold mb-2">
                    {status === "completed" ? (
                      <CheckCircle2 className="h-5 w-5 text-emerald-400" />
                    ) : status === "active" ? (
                      <span className="h-3 w-3 rounded-full bg-cyan-400 animate-ping" />
                    ) : status === "failed" ? (
                      <XCircle className="h-5 w-5 text-rose-400" />
                    ) : (
                      <span className="font-mono text-[10px] text-gray-500">{idx + 1}</span>
                    )}
                  </div>

                  <span className="font-mono text-[11px] font-medium leading-tight">
                    {stage.label}
                  </span>
                </motion.div>
              );
            })}
          </div>
        </section>

        {/* Body Views */}
        <section className="space-y-8 pb-20">
          {/* Subsystem 3: Sandbox Tester View */}
          <SandboxTesterView
            deploymentId={id}
            sandboxId={deployment?.sandbox_id || "sbx-89f1a2"}
            pipelineState={activeState}
            testResult={deployment?.last_test_result}
            logs={rawLogs}
            onRerunTests={handleRedeploy}
          />

          {/* Subsystem 4: Final Deployment Live View */}
          <FinalDeploymentView
            deploymentId={id}
            deployment={deployment}
            onRefresh={loadDeployment}
          />
        </section>
      </div>
    </main>
  );
}

export default function DeployPipelinePage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#090a0d] p-8 text-white">Loading pipeline...</div>}>
      <DeployPipelineContent />
    </Suspense>
  );
}
