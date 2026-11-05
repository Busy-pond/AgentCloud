"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import {
  ShieldAlert,
  AlertTriangle,
  Info,
  Sparkles,
  KeyRound,
  RefreshCw,
  Server,
  Layers,
  Database,
  CheckCircle2,
  ExternalLink,
  ChevronRight,
  Plus,
} from "lucide-react";
import { ReadinessIssue, ScanReport } from "@/lib/api/types";
import { deploymentsApi } from "@/lib/api/deploymentsApi";
import {
  AnalyzerPipelineDAG,
  ReadinessGauge,
  EvidenceSunburst,
} from "@/components/services/RepositoryScannerDAG";
import {
  DEMO_ANALYSIS_BEFORE,
  DEMO_ANALYSIS_AFTER,
} from "@/lib/services/serviceSimStore";

interface RepositoryScannerViewProps {
  deploymentId: string;
  scanReport?: ScanReport | null;
  onRefresh?: () => void;
  onSecretsUpdated?: () => void;
}

export default function RepositoryScannerView({
  deploymentId,
  scanReport,
  onRefresh,
  onSecretsUpdated,
}: RepositoryScannerViewProps) {
  const [filter, setFilter] = useState<"ALL" | "BLOCKER" | "WARNING" | "INFO">("ALL");
  const [selectedIssue, setSelectedIssue] = useState<ReadinessIssue | null>(null);
  const [secretDrawerOpen, setSecretDrawerOpen] = useState(false);
  const [secretKey, setSecretKey] = useState("");
  const [secretValue, setSecretValue] = useState("");
  const [submittingSecret, setSubmittingSecret] = useState(false);
  const [secretSuccessMsg, setSecretSuccessMsg] = useState("");
  const [isScanning, setIsScanning] = useState(false);

  // Default fallback data if scan report not yet generated
  const report: ScanReport = scanReport || {
    repository_name: "AgentCloud/demo-service",
    commit_sha: "a9f8b2c",
    deployment_ready: false,
    blocking_count: 2,
    warning_count: 1,
    issues: [
      {
        id: "DOCKERFILE_MISSING",
        category: "Build",
        severity: "error",
        deployment_blocking: true,
        component: "Backend",
        message: "No Dockerfile or container specification found in repository root.",
        remediable_by_agent: true,
        target_path: "Dockerfile",
        line_number: 1,
        actions: ["Generate multi-stage Dockerfile", "Configure non-root user", "Expose port 8000"],
      },
      {
        id: "DATABASE_URL_MISSING",
        category: "Environment",
        severity: "error",
        deployment_blocking: true,
        component: "Database",
        message: "Application requires DATABASE_URL for Postgres connection pooling.",
        remediable_by_agent: false,
        target_path: ".env.example",
        line_number: 12,
        actions: ["Set DATABASE_URL secret", "Validate connection URI format"],
      },
      {
        id: "PORT_BINDING_WARNING",
        category: "Networking",
        severity: "warning",
        deployment_blocking: false,
        component: "Server",
        message: "FastAPI server bind address defaulted to 127.0.0.1 instead of 0.0.0.0.",
        remediable_by_agent: true,
        target_path: "src/main.py",
        line_number: 45,
        actions: ["Change uvicorn.run host to '0.0.0.0'"],
      },
    ],
    raw_analysis: {
      components: [
        {
          name: "FastAPI API Service",
          type: "Backend Web Service",
          framework: "FastAPI",
          language: "Python 3.12",
          port: 8000,
          entry_point: "apps/backend/main.py",
          dockerfile_present: false,
        },
      ],
      database: {
        detected: true,
        type: "PostgreSQL 16",
      },
      environment: {
        required_variables: ["DATABASE_URL", "SECRET_KEY", "CORS_ORIGINS"],
        missing_variables: ["DATABASE_URL"],
      },
    },
    scanned_at: new Date().toISOString(),
  };

  const filteredIssues = report.issues.filter((issue) => {
    if (filter === "BLOCKER") return issue.deployment_blocking || issue.severity === "error";
    if (filter === "WARNING") return issue.severity === "warning";
    if (filter === "INFO") return issue.severity === "info";
    return true;
  });

  const handleManualScan = () => {
    setIsScanning(true);
    setTimeout(() => {
      setIsScanning(false);
      if (onRefresh) onRefresh();
    }, 1200);
  };

  const handleSubmitSecret = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!secretKey.trim() || !secretValue.trim()) return;

    setSubmittingSecret(true);
    try {
      await deploymentsApi.submitSecrets(deploymentId, {
        [secretKey.trim()]: secretValue.trim(),
      });
      setSecretSuccessMsg(`Secret ${secretKey.trim()} securely submitted.`);
      setSecretKey("");
      setSecretValue("");
      if (onSecretsUpdated) onSecretsUpdated();
      setTimeout(() => {
        setSecretDrawerOpen(false);
        setSecretSuccessMsg("");
      }, 1500);
    } catch (err: unknown) {
      alert(`Failed to submit secret: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setSubmittingSecret(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Header Card */}
      <div className="relative overflow-hidden rounded-xl border border-zinc-800 bg-[#121215] p-6">
        {/* Subtle Radar sweep animation during active scan */}
        {isScanning && (
          <motion.div
            className="pointer-events-none absolute inset-0 bg-gradient-to-r from-transparent via-emerald-500/[0.08] to-transparent"
            initial={{ x: "-100%" }}
            animate={{ x: "200%" }}
            transition={{ repeat: Infinity, duration: 1.5, ease: "linear" }}
          />
        )}

        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="flex h-7 w-7 items-center justify-center rounded-lg border border-zinc-700 bg-zinc-900 text-emerald-400">
                <Layers className="h-4 w-4" />
              </span>
              <h2 className="text-xl font-semibold text-zinc-100">Repository Scanner</h2>
              <span className="rounded-full border border-zinc-800 bg-[#09090b] px-2.5 py-0.5 font-mono text-xs text-zinc-400">
                SHA: {report.commit_sha.slice(0, 7)}
              </span>
            </div>
            <p className="mt-1 text-sm text-zinc-400">
              Automated detection of frameworks, container readiness, database bindings, and deployment blockers.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={handleManualScan}
              disabled={isScanning}
              className="inline-flex items-center gap-2 rounded-md border border-zinc-700 bg-zinc-900 px-4 py-2 text-xs font-medium text-zinc-200 transition-all hover:bg-zinc-800 hover:text-white"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${isScanning ? "animate-spin text-emerald-400" : ""}`} />
              {isScanning ? "Scanning..." : "Re-Scan Repository"}
            </button>
            <button
              onClick={() => setSecretDrawerOpen(true)}
              className="inline-flex items-center gap-2 rounded-md bg-zinc-100 px-4 py-2 text-xs font-semibold text-zinc-950 transition-all hover:bg-white"
            >
              <KeyRound className="h-3.5 w-3.5" />
              Manage Secrets
            </button>
          </div>
        </div>

        {/* Framework & Runtime Classifications */}
        <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {report.raw_analysis?.components?.map((comp, idx) => (
            <div
              key={idx}
              className="rounded-md border border-zinc-800 bg-[#09090b] p-4 transition-all hover:border-zinc-700"
            >
              <div className="flex items-center justify-between text-xs text-zinc-400">
                <span>Classification</span>
                <span className="flex items-center gap-1 font-mono text-[10px] text-emerald-400">
                  <Server className="h-3 w-3" /> Port {comp.port || 8000}
                </span>
              </div>
              <div className="mt-2 text-base font-semibold text-zinc-100">{comp.framework || "Web Service"}</div>
              <div className="mt-1 flex items-center gap-2 font-mono text-xs text-zinc-400">
                <span>{comp.language || "Python"}</span>
                <span>•</span>
                <span className="truncate">{comp.entry_point || "main.py"}</span>
              </div>
            </div>
          ))}

          {/* Database Detection */}
          <div className="rounded-md border border-zinc-800 bg-[#09090b] p-4">
            <div className="flex items-center justify-between text-xs text-zinc-400">
              <span>Database Binding</span>
              <Database className="h-3.5 w-3.5 text-purple-400" />
            </div>
            <div className="mt-2 text-base font-semibold text-zinc-100">
              {report.raw_analysis?.database?.detected
                ? report.raw_analysis.database.type || "PostgreSQL"
                : "No Database"}
            </div>
            <div className="mt-1 text-xs text-zinc-400">
              {report.raw_analysis?.database?.detected ? "Requires DB connection URI" : "Stateless service"}
            </div>
          </div>

          {/* Secrets Status */}
          <div className="rounded-md border border-zinc-800 bg-[#09090b] p-4">
            <div className="flex items-center justify-between text-xs text-zinc-400">
              <span>Environment Variables</span>
              <KeyRound className="h-3.5 w-3.5 text-amber-400" />
            </div>
            <div className="mt-2 text-base font-semibold text-zinc-100">
              {report.raw_analysis?.environment?.missing_variables?.length
                ? `${report.raw_analysis.environment.missing_variables.length} Missing`
                : "All Secrets Ready"}
            </div>
            <div className="mt-1 text-xs text-amber-300/80">
              {report.raw_analysis?.environment?.missing_variables?.join(", ") || "No required secrets pending"}
            </div>
          </div>

          {/* Overall Readiness */}
          <div className="rounded-md border border-zinc-800 bg-[#09090b] p-4">
            <div className="flex items-center justify-between text-xs text-zinc-400">
              <span>Readiness State</span>
              {report.blocking_count === 0 ? (
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
              ) : (
                <ShieldAlert className="h-4 w-4 text-rose-400" />
              )}
            </div>
            <div
              className={`mt-2 text-base font-semibold ${
                report.blocking_count === 0 ? "text-emerald-400" : "text-rose-400"
              }`}
            >
              {report.blocking_count === 0 ? "Ready to Deploy" : `${report.blocking_count} Blockers`}
            </div>
            <div className="mt-1 text-xs text-zinc-400">
              {report.warning_count} non-blocking warnings detected
            </div>
          </div>
        </div>
      </div>

      {/* Animated 9-Stage Analyzer Pipeline DAG + Readiness Gauge & Evidence Sunburst */}
      <AnalyzerPipelineDAG
        data={report.blocking_count === 0 ? DEMO_ANALYSIS_AFTER : DEMO_ANALYSIS_BEFORE}
        scanning={isScanning}
        onTriggerRescan={handleManualScan}
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-4 rounded-xl border border-zinc-800 bg-[#121215] p-5 flex flex-col justify-between">
          <div>
            <span className="text-[11px] font-mono uppercase tracking-wider text-zinc-400">
              Readiness Telemetry
            </span>
            <h4 className="text-sm font-semibold text-zinc-100 mt-0.5">
              Deployment Readiness Score
            </h4>
          </div>
          <ReadinessGauge
            value={report.blocking_count === 0 ? 94 : 58}
            ghost={report.blocking_count === 0 ? 58 : null}
          />
        </div>

        <div className="lg:col-span-8 rounded-xl border border-zinc-800 bg-[#121215] p-5">
          <div className="mb-3">
            <span className="text-[11px] font-mono uppercase tracking-wider text-zinc-400">
              AST &amp; Manifest Signals
            </span>
            <h4 className="text-sm font-semibold text-zinc-100 mt-0.5">
              Multi-Channel Evidence Sunburst
            </h4>
          </div>
          <EvidenceSunburst
            data={report.blocking_count === 0 ? DEMO_ANALYSIS_AFTER : DEMO_ANALYSIS_BEFORE}
          />
        </div>
      </div>

      {/* Filter Tabs & Issue List */}
      <div className="rounded-xl border border-zinc-800 bg-[#121215] p-6">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-white/[0.08] pb-4">
          <div className="flex items-center gap-2">
            {(["ALL", "BLOCKER", "WARNING", "INFO"] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setFilter(tab)}
                className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-all ${
                  filter === tab
                    ? "bg-white/10 text-white shadow-sm"
                    : "text-gray-400 hover:bg-white/[0.04] hover:text-gray-200"
                }`}
              >
                {tab}
                {tab === "BLOCKER" && report.blocking_count > 0 && (
                  <span className="ml-1.5 rounded-full bg-rose-500/20 px-1.5 py-0.2 font-mono text-[10px] text-rose-300">
                    {report.blocking_count}
                  </span>
                )}
              </button>
            ))}
          </div>
          <span className="text-xs text-gray-400">
            Showing {filteredIssues.length} of {report.issues.length} detected findings
          </span>
        </div>

        {/* Issue Cards */}
        <div className="mt-4 space-y-3">
          {filteredIssues.map((issue) => (
            <motion.div
              key={issue.id}
              layout
              initial={{ opacity: 0, y: 4 }}
              animate={{ opacity: 1, y: 0 }}
              onClick={() => setSelectedIssue(selectedIssue?.id === issue.id ? null : issue)}
              className={`cursor-pointer rounded-xl border p-4 transition-all ${
                issue.deployment_blocking
                  ? "border-rose-500/30 bg-rose-950/[0.08] hover:border-rose-500/50"
                  : issue.severity === "warning"
                  ? "border-amber-500/20 bg-amber-950/[0.05] hover:border-amber-500/40"
                  : "border-white/[0.08] bg-[#0c0e14] hover:border-white/[0.15]"
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex items-start gap-3">
                  <span className="mt-0.5">
                    {issue.deployment_blocking ? (
                      <ShieldAlert className="h-5 w-5 text-rose-400" />
                    ) : issue.severity === "warning" ? (
                      <AlertTriangle className="h-5 w-5 text-amber-400" />
                    ) : (
                      <Info className="h-5 w-5 text-sky-400" />
                    )}
                  </span>
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-semibold uppercase tracking-wider text-white">
                        {issue.id}
                      </span>
                      {issue.deployment_blocking && (
                        <span className="rounded bg-rose-500/20 px-2 py-0.5 font-mono text-[10px] font-semibold text-rose-300">
                          BLOCKER
                        </span>
                      )}
                      {issue.remediable_by_agent && (
                        <span className="inline-flex items-center gap-1 rounded bg-emerald-500/20 px-2 py-0.5 font-mono text-[10px] font-medium text-emerald-300">
                          <Sparkles className="h-2.5 w-2.5" />
                          AI Remediable
                        </span>
                      )}
                      {issue.component && (
                        <span className="rounded bg-white/[0.06] px-2 py-0.5 text-[10px] text-gray-300">
                          {issue.component}
                        </span>
                      )}
                    </div>
                    <p className="mt-1 text-sm text-gray-300">{issue.message}</p>
                    {issue.target_path && (
                      <div className="mt-2 flex items-center gap-2 font-mono text-xs text-gray-400">
                        <span className="text-gray-500">Target:</span>
                        <span className="rounded bg-black/40 px-2 py-0.5 text-gray-300">
                          {issue.target_path}
                          {issue.line_number ? `:${issue.line_number}` : ""}
                        </span>
                      </div>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-2 text-xs text-gray-400">
                  <span>{selectedIssue?.id === issue.id ? "Hide Details" : "Details"}</span>
                  <ChevronRight
                    className={`h-4 w-4 transition-transform ${
                      selectedIssue?.id === issue.id ? "rotate-90" : ""
                    }`}
                  />
                </div>
              </div>

              {/* Collapsible Action Drawer */}
              <AnimatePresence>
                {selectedIssue?.id === issue.id && (
                  <motion.div
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: "auto", opacity: 1 }}
                    exit={{ height: 0, opacity: 0 }}
                    className="mt-4 border-t border-white/[0.08] pt-4"
                  >
                    <div className="text-xs font-medium uppercase tracking-wider text-gray-400">
                      Recommended Remediation Steps
                    </div>
                    <ul className="mt-2 space-y-1 text-xs text-gray-300">
                      {issue.actions?.map((action, aidx) => (
                        <li key={aidx} className="flex items-center gap-2">
                          <span className="h-1.5 w-1.5 rounded-full bg-cyan-400" />
                          {action}
                        </li>
                      ))}
                    </ul>
                    {issue.remediable_by_agent && (
                      <div className="mt-3 inline-flex items-center gap-2 rounded-lg bg-cyan-950/40 border border-cyan-500/30 px-3 py-2 text-xs text-cyan-200">
                        <Sparkles className="h-4 w-4 text-cyan-400" />
                        This blocker will be autonomously repaired by the Remediation Agent during the pipeline.
                      </div>
                    )}
                  </motion.div>
                )}
              </AnimatePresence>
            </motion.div>
          ))}
        </div>
      </div>

      {/* Secrets Management Drawer */}
      <AnimatePresence>
        {secretDrawerOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
            <motion.div
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.95, opacity: 0 }}
              className="w-full max-w-md rounded-xl border border-zinc-800 bg-[#121215] p-6 shadow-2xl"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-base font-semibold text-zinc-100">
                  <KeyRound className="h-5 w-5 text-emerald-400" />
                  Add Secret Variable
                </div>
                <button
                  onClick={() => setSecretDrawerOpen(false)}
                  className="rounded-lg p-1 text-zinc-400 hover:bg-zinc-800 hover:text-white"
                >
                  ✕
                </button>
              </div>
              <p className="mt-1 text-xs text-zinc-400">
                Encrypted and injected into the pipeline sandbox and production container.
              </p>

              {secretSuccessMsg && (
                <div className="mt-4 rounded-md border border-emerald-500/30 bg-emerald-950/30 p-3 text-xs text-emerald-300">
                  {secretSuccessMsg}
                </div>
              )}

              <form onSubmit={handleSubmitSecret} className="mt-4 space-y-4">
                <div>
                  <label className="block text-xs font-medium text-zinc-300">Key Name</label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. DATABASE_URL"
                    value={secretKey}
                    onChange={(e) => setSecretKey(e.target.value.toUpperCase())}
                    className="mt-1 w-full rounded-md border border-zinc-800 bg-[#09090b] px-3 py-2 text-sm text-zinc-100 placeholder-zinc-500 outline-none focus:border-zinc-600"
                  />
                </div>

                <div>
                  <label className="block text-xs font-medium text-zinc-300">Value</label>
                  <textarea
                    required
                    placeholder="postgresql://user:pass@localhost:5432/db"
                    value={secretValue}
                    onChange={(e) => setSecretValue(e.target.value)}
                    rows={3}
                    className="mt-1 w-full rounded-md border border-zinc-800 bg-[#09090b] px-3 py-2 text-sm font-mono text-zinc-100 placeholder-zinc-500 outline-none focus:border-zinc-600"
                  />
                </div>

                <div className="flex justify-end gap-3 pt-2">
                  <button
                    type="button"
                    onClick={() => setSecretDrawerOpen(false)}
                    className="rounded-md border border-zinc-800 px-4 py-2 text-xs font-medium text-zinc-400 hover:bg-zinc-900"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={submittingSecret}
                    className="rounded-md bg-zinc-100 px-4 py-2 text-xs font-semibold text-zinc-950 hover:bg-white disabled:opacity-50"
                  >
                    {submittingSecret ? "Encrypting & Storing..." : "Save Secret"}
                  </button>
                </div>
              </form>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
}

