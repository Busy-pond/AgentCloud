"use client";

import {
  Activity,
  CheckCircle2,
  XCircle,
  RotateCw,
  Server,
  Zap,
  ShieldAlert,
} from "lucide-react";
import { TestResult, DeploymentState } from "@/lib/api/types";
import AnsiTerminal from "@/components/sandbox/AnsiTerminal";
import {
  LiveMetricChart,
  LifecycleRibbon,
  IsolationShieldCard,
  ProcessBubblesCard,
} from "@/components/services/SandboxVitalsDashboard";
import {
  DEMO_SANDBOX_TIMELINE,
  DEMO_SANDBOX_PROCESSES,
  type SandboxMetricSample,
} from "@/lib/services/serviceSimStore";
import { useEffect, useState } from "react";
import { servicesApi } from "@/lib/api/servicesApi";
import type { ProcessBubbleInput } from "@/lib/services/svgChartUtils";

interface SandboxTesterViewProps {
  deploymentId: string;
  sandboxId?: string | null;
  pipelineState?: DeploymentState;
  testResult?: TestResult | null;
  logs?: string[];
  onRerunTests?: () => void;
}

export default function SandboxTesterView({
  deploymentId,
  sandboxId = "sbx-89f1a2",
  pipelineState = "TESTING",
  testResult,
  logs = [],
  onRerunTests,
}: SandboxTesterViewProps) {
  const [liveSamples, setLiveSamples] =
    useState<SandboxMetricSample[]>(DEMO_SANDBOX_TIMELINE);
  const [liveProcesses, setLiveProcesses] =
    useState<ProcessBubbleInput[]>(DEMO_SANDBOX_PROCESSES);

  useEffect(() => {
    const targetId = sandboxId || deploymentId;
    if (!targetId) return;
    let cancelled = false;

    servicesApi
      .getSandboxMetrics(targetId, true, 50)
      .then((res) => {
        if (cancelled) return;
        if (Array.isArray(res) && res.length > 0) {
          setLiveSamples(res);
        }
      })
      .catch(() => {});

    servicesApi
      .getSandboxProcesses(targetId)
      .then((res) => {
        if (cancelled) return;
        const list = Array.isArray(res) ? res : res?.processes;
        if (Array.isArray(list) && list.length > 0) {
          setLiveProcesses(list);
        }
      })
      .catch(() => {});

    return () => {
      cancelled = true;
    };
  }, [deploymentId, sandboxId]);
  const result: TestResult = testResult || {
    passed: pipelineState === "PASSED" || pipelineState === "RUNNING",
    exit_code: pipelineState === "FAILED" ? 1 : 0,
    stdout:
      "Container image built successfully.\nFastAPI server initialized on port 8000.\nDatabase connection established to PostgreSQL 16.\nGET /health -> 200 OK (latency: 14ms)\nAll 12 smoke tests passed.",
    stderr: "",
    duration_ms: 4200,
    test_suite: "Automated Container Smoke Test",
    port: 8000,
    error_summary:
      pipelineState === "FAILED"
        ? "Container health check timed out after 30 seconds on port 8000"
        : null,
  };

  const terminalLogs =
    logs.length > 0
      ? logs
      : [
          "[SANDBOX:INIT] Spawning isolated ephemeral container sandbox...",
          `[SANDBOX:CONTAINER] ID: ${sandboxId || "sbx-89f1a2"} bound to network bridge agentcloud_net`,
          "[DOCKER:BUILD] Step 1/8 : FROM python:3.12-slim-bookworm",
          "[DOCKER:BUILD] Step 2/8 : WORKDIR /app",
          "[DOCKER:BUILD] Step 3/8 : COPY requirements.txt .",
          "[DOCKER:BUILD] Step 4/8 : RUN pip install --no-cache-dir -r requirements.txt",
          "[DOCKER:BUILD] Successfully built image sha256:d819e0fa982",
          "[PROBE:PORT] Probing internal socket 0.0.0.0:8000...",
          "[PROBE:PORT] Socket reachable. Response received in 12ms.",
          "[PROBE:HEALTH] Executing HTTP GET probe on http://localhost:8000/health",
          "[PROBE:HEALTH] Received HTTP 200 OK - Health probe succeeded.",
          "[SANDBOX:VERIFY] All automated container checks passed without defects.",
        ];

  return (
    <div className="space-y-4">
      {/* Sandbox Header & Metrics */}
      <div className="rounded-lg border border-zinc-800 bg-[#121215] p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-md border border-zinc-700 bg-zinc-900 text-zinc-200">
              <Server className="h-4 w-4" />
            </span>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-[15px] font-semibold text-zinc-100">
                  Sandbox Tester
                </h2>
                <span className="rounded border border-zinc-700 bg-zinc-900 px-2 py-0.5 font-mono text-xs text-zinc-200">
                  {sandboxId || "sbx-active"}
                </span>
                <span className="rounded border border-zinc-800 bg-zinc-950 px-2 py-0.5 font-mono text-xs text-zinc-400">
                  Port {result.port || 8000}
                </span>
              </div>
              <p className="mt-0.5 text-xs text-zinc-400">
                Ephemeral Docker runtime validating build integrity, socket bindings, and container health probes.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {onRerunTests && (
              <button
                type="button"
                onClick={onRerunTests}
                className="inline-flex h-8 items-center gap-1.5 rounded-md border border-zinc-700 bg-zinc-900 px-3 text-xs font-medium text-zinc-200 transition-colors hover:border-zinc-600 hover:bg-zinc-800 hover:text-white"
              >
                <RotateCw className="h-3.5 w-3.5" />
                <span>Rerun Test Suite</span>
              </button>
            )}
          </div>
        </div>

        {/* Verification Checkpoints */}
        <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-3">
          {/* Health Probe Monitor */}
          <div className="rounded-md border border-zinc-800 bg-[#09090b] p-3.5">
            <div className="flex items-center justify-between text-xs text-zinc-400">
              <span>HTTP Health Probe</span>
              <Activity className="h-3.5 w-3.5 text-emerald-500" />
            </div>
            <div className="mt-1.5 flex items-center gap-2 text-sm font-semibold text-zinc-100">
              <span className="h-2 w-2 rounded-full bg-emerald-500" />
              <span>HTTP 200 OK</span>
            </div>
            <div className="mt-1 flex items-center justify-between font-mono text-[11px] text-zinc-500">
              <span>Target: GET /health</span>
              <span className="text-emerald-400">14ms latency</span>
            </div>
          </div>

          {/* Port Binding Check */}
          <div className="rounded-md border border-zinc-800 bg-[#09090b] p-3.5">
            <div className="flex items-center justify-between text-xs text-zinc-400">
              <span>Socket Ingress</span>
              <Zap className="h-3.5 w-3.5 text-blue-400" />
            </div>
            <div className="mt-1.5 font-mono text-sm font-semibold text-zinc-100">
              0.0.0.0:{result.port || 8000}
            </div>
            <div className="mt-1 text-[11px] text-emerald-400">
              Bound to all container interfaces
            </div>
          </div>

          {/* Test Suite Outcome */}
          <div className="rounded-md border border-zinc-800 bg-[#09090b] p-3.5">
            <div className="flex items-center justify-between text-xs text-zinc-400">
              <span>Smoke Test Result</span>
              {result.passed ? (
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" />
              ) : (
                <XCircle className="h-3.5 w-3.5 text-red-500" />
              )}
            </div>
            <div
              className={`mt-1.5 text-sm font-semibold ${
                result.passed ? "text-emerald-400" : "text-red-400"
              }`}
            >
              {result.passed ? "Passed All Checks" : "Verification Failed"}
            </div>
            <div className="mt-1 font-mono text-[11px] text-zinc-500">
              Execution duration: {(result.duration_ms / 1000).toFixed(1)}s
            </div>
          </div>
        </div>

        {/* Diagnostic Alert Banner if Failed */}
        {!result.passed && result.error_summary && (
          <div className="mt-4 flex items-start gap-3 rounded-md border border-red-500/30 bg-red-950/20 p-3.5 text-xs text-red-300">
            <ShieldAlert className="h-4 w-4 shrink-0 text-red-400" />
            <div>
              <div className="font-semibold text-red-200">
                Defect Detected in Ephemeral Sandbox
              </div>
              <div className="mt-1 font-mono text-red-300/90">
                {result.error_summary}
              </div>
              <div className="mt-1.5 text-[11px] text-red-400">
                Context handed to Remediation Agent ({deploymentId}) to synthesize patch attempt.
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Live Area Charts, 8-Stage Lifecycle Ribbon, 6-Point Shield & Process Bubbles */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <LiveMetricChart
          title="CPU Utilization"
          unit="%"
          color="#10b981"
          samples={liveSamples}
          accessor={(s) => s.cpu}
          yMax={100}
          subtitle="1.0 vCPU quota enforced"
        />
        <LiveMetricChart
          title="Memory RSS"
          unit=" MB"
          color="#a855f7"
          samples={liveSamples}
          accessor={(s) => s.mem_mb}
          yMax={512}
          subtitle="512 MB cgroup hard cap"
        />
        <LiveMetricChart
          title="Active Processes"
          unit=" pids"
          color="#f59e0b"
          samples={liveSamples}
          accessor={(s) => s.pids}
          yMax={24}
          subtitle="64 PID fork-bomb ceiling"
        />
      </div>

      <div className="rounded-lg border border-zinc-800 bg-[#121215] p-5">
        <div className="mb-3 flex items-center justify-between">
          <span className="text-xs font-mono uppercase tracking-wider text-zinc-400">
            Sandbox Verification Lifecycle
          </span>
          <span className="text-xs font-mono text-emerald-400">
            State: {result.passed ? "RUNNING" : "HEALTH_CHECK"}
          </span>
        </div>
        <LifecycleRibbon
          samples={liveSamples}
          currentState={result.passed ? "RUNNING" : "HEALTH_CHECK"}
        />
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <IsolationShieldCard />
        <ProcessBubblesCard processes={liveProcesses} />
      </div>

      {/* Real-time ANSI Terminal */}
      <AnsiTerminal
        title={`Test Runner Output (${sandboxId || "sandbox"})`}
        logs={terminalLogs}
      />
    </div>
  );
}
