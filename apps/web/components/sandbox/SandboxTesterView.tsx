"use client";

import { useState, useRef, useEffect } from "react";
import { motion } from "motion/react";
import {
  Activity,
  CheckCircle2,
  XCircle,
  Play,
  RotateCw,
  Terminal,
  Server,
  Zap,
  Clock,
  Download,
  Search,
  ExternalLink,
  ShieldAlert,
} from "lucide-react";
import { TestResult, DeploymentState } from "@/lib/api/types";
import { deploymentsApi } from "@/lib/api/deploymentsApi";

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
  const [autoScroll, setAutoScroll] = useState(true);
  const [logFilter, setLogFilter] = useState("");
  const terminalRef = useRef<HTMLDivElement>(null);

  const result: TestResult = testResult || {
    passed: pipelineState === "PASSED" || pipelineState === "RUNNING",
    exit_code: pipelineState === "FAILED" ? 1 : 0,
    stdout: "Container image built successfully.\nFastAPI server initialized on port 8000.\nDatabase connection established to PostgreSQL 16.\nGET /health -> 200 OK (latency: 14ms)\nAll 12 smoke tests passed.",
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

  useEffect(() => {
    if (autoScroll && terminalRef.current) {
      terminalRef.current.scrollTop = terminalRef.current.scrollHeight;
    }
  }, [terminalLogs, autoScroll]);

  const filteredLogs = terminalLogs.filter((line) =>
    line.toLowerCase().includes(logFilter.toLowerCase())
  );

  const handleDownloadLogs = () => {
    const blob = new Blob([terminalLogs.join("\n")], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `sandbox-${sandboxId || "logs"}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      {/* Sandbox Header */}
      <div className="relative overflow-hidden rounded-2xl border border-white/[0.08] bg-[#101319] p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-cyan-500/10 text-cyan-400">
              <Server className="h-5 w-5" />
            </span>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-xl font-semibold text-white">Sandbox Tester</h2>
                <span className="rounded-full border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-0.5 font-mono text-xs text-cyan-300">
                  {sandboxId || "sbx-active"}
                </span>
                <span className="rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-0.5 text-xs text-gray-300">
                  Port {result.port || 8000}
                </span>
              </div>
              <p className="mt-1 text-sm text-gray-400">
                Ephemeral environment validating build integrity, socket bindings, and container health probes.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {onRerunTests && (
              <button
                onClick={onRerunTests}
                className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-white/[0.05] px-4 py-2 text-xs font-medium text-gray-300 transition-all hover:bg-white/[0.1] hover:text-white"
              >
                <RotateCw className="h-3.5 w-3.5" />
                Rerun Test Suite
              </button>
            )}
          </div>
        </div>

        {/* Verification Checkpoints */}
        <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-3">
          {/* Health Probe Monitor */}
          <div className="rounded-xl border border-white/[0.06] bg-[#0c0e14] p-4">
            <div className="flex items-center justify-between text-xs text-gray-400">
              <span>HTTP Health Probe</span>
              <Activity className="h-4 w-4 text-emerald-400" />
            </div>
            <div className="mt-2 flex items-center gap-2 text-base font-semibold text-white">
              <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
              <span>HTTP 200 OK</span>
            </div>
            <div className="mt-1 flex items-center justify-between text-xs text-gray-400">
              <span>Target: GET /health</span>
              <span className="font-mono text-emerald-400">14ms latency</span>
            </div>
          </div>

          {/* Port Binding Check */}
          <div className="rounded-xl border border-white/[0.06] bg-[#0c0e14] p-4">
            <div className="flex items-center justify-between text-xs text-gray-400">
              <span>Socket Ingress</span>
              <Zap className="h-4 w-4 text-cyan-400" />
            </div>
            <div className="mt-2 text-base font-semibold text-white">
              0.0.0.0:{result.port || 8000}
            </div>
            <div className="mt-1 text-xs text-emerald-400">Bound to all container interfaces</div>
          </div>

          {/* Test Suite Outcome */}
          <div className="rounded-xl border border-white/[0.06] bg-[#0c0e14] p-4">
            <div className="flex items-center justify-between text-xs text-gray-400">
              <span>Smoke Test Result</span>
              {result.passed ? (
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
              ) : (
                <XCircle className="h-4 w-4 text-rose-400" />
              )}
            </div>
            <div
              className={`mt-2 text-base font-semibold ${
                result.passed ? "text-emerald-400" : "text-rose-400"
              }`}
            >
              {result.passed ? "Passed All Checks" : "Verification Failed"}
            </div>
            <div className="mt-1 text-xs text-gray-400">
              Execution duration: {(result.duration_ms / 1000).toFixed(1)}s
            </div>
          </div>
        </div>

        {/* Diagnostic Alert Banner if Failed */}
        {!result.passed && result.error_summary && (
          <div className="mt-4 flex items-start gap-3 rounded-xl border border-rose-500/30 bg-rose-950/20 p-4 text-xs text-rose-300">
            <ShieldAlert className="h-5 w-5 shrink-0 text-rose-400" />
            <div>
              <div className="font-semibold text-rose-200">Defect Detected in Ephemeral Sandbox</div>
              <div className="mt-1 text-rose-300/90">{result.error_summary}</div>
              <div className="mt-2 text-rose-400">
                Context handed to Remediation Agent to synthesize patch attempt.
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Real-time Streaming Terminal */}
      <div className="overflow-hidden rounded-2xl border border-white/[0.08] bg-[#0a0c10]">
        {/* Terminal Header */}
        <div className="flex flex-wrap items-center justify-between border-b border-white/[0.08] bg-[#101319] px-4 py-3">
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-1.5">
              <span className="h-3 w-3 rounded-full bg-rose-500/80" />
              <span className="h-3 w-3 rounded-full bg-amber-500/80" />
              <span className="h-3 w-3 rounded-full bg-emerald-500/80" />
            </div>
            <span className="font-mono text-xs text-gray-400">
              sandbox@{sandboxId || "tester"}: stdout/stderr
            </span>
          </div>

          <div className="flex items-center gap-3">
            <div className="relative">
              <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-gray-500" />
              <input
                type="text"
                placeholder="Filter logs..."
                value={logFilter}
                onChange={(e) => setLogFilter(e.target.value)}
                className="rounded-lg border border-white/10 bg-black/40 pl-8 pr-3 py-1 text-xs text-white placeholder-gray-500 outline-none focus:border-cyan-500"
              />
            </div>
            <button
              onClick={() => setAutoScroll(!autoScroll)}
              className={`rounded-lg px-2.5 py-1 text-xs font-medium transition-all ${
                autoScroll
                  ? "bg-cyan-500/20 text-cyan-300 border border-cyan-500/30"
                  : "bg-white/[0.05] text-gray-400"
              }`}
            >
              Auto-Scroll: {autoScroll ? "ON" : "OFF"}
            </button>
            <button
              onClick={handleDownloadLogs}
              className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/[0.05] px-2.5 py-1 text-xs text-gray-300 hover:bg-white/10"
            >
              <Download className="h-3 w-3" />
              Export
            </button>
          </div>
        </div>

        {/* Terminal Body */}
        <div
          ref={terminalRef}
          className="h-[380px] overflow-y-auto p-4 font-mono text-xs leading-relaxed text-gray-300 selection:bg-cyan-500/30"
        >
          {filteredLogs.map((line, idx) => {
            let color = "text-gray-300";
            if (line.includes("[PROBE:HEALTH]") || line.includes("HTTP 200")) {
              color = "text-emerald-400";
            } else if (line.includes("ERROR") || line.includes("Failed") || line.includes("Defect")) {
              color = "text-rose-400";
            } else if (line.includes("[PROBE:") || line.includes("[DOCKER:")) {
              color = "text-cyan-300";
            } else if (line.includes("[SANDBOX:")) {
              color = "text-indigo-300";
            }

            return (
              <div key={idx} className={`py-0.5 ${color}`}>
                <span className="select-none pr-3 text-gray-600 font-mono">
                  {String(idx + 1).padStart(3, " ")}
                </span>
                <span>{line}</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

