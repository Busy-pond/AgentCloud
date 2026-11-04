"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import {
  Sparkles,
  CheckCircle2,
  XCircle,
  RotateCcw,
  GitPullRequest,
  FileCode,
  Terminal,
  Cpu,
  Check,
  Copy,
  ChevronDown,
  Layers,
  Clock,
  ArrowRight,
  ShieldCheck,
} from "lucide-react";
import {
  RemediationChangesResponse,
  RemediationJobResult,
  RemediationJobStatus,
  DeploymentState,
} from "@/lib/api/types";
import { deploymentsApi } from "@/lib/api/deploymentsApi";

interface RemediationAgentViewProps {
  deploymentId: string;
  pipelineState?: DeploymentState;
  remediationStatus?: RemediationJobStatus | null;
  remediationChanges?: RemediationChangesResponse | null;
  remediationResult?: RemediationJobResult | null;
  onActionComplete?: () => void;
}

export default function RemediationAgentView({
  deploymentId,
  pipelineState = "AWAITING_APPROVAL",
  remediationStatus,
  remediationChanges,
  remediationResult,
  onActionComplete,
}: RemediationAgentViewProps) {
  const [activeFileIndex, setActiveFileIndex] = useState(0);
  const [isApproving, setIsApproving] = useState(false);
  const [isRejecting, setIsRejecting] = useState(false);
  const [isRerunning, setIsRerunning] = useState(false);
  const [isOpeningPr, setIsOpeningPr] = useState(false);
  const [approvedSuccess, setApprovedSuccess] = useState(false);
  const [copiedDiff, setCopiedDiff] = useState(false);

  // Fallback default diff & changes if not fetched yet
  const changes: RemediationChangesResponse = remediationChanges || {
    deployment_id: deploymentId,
    state: pipelineState,
    summary: {
      files_added: 1,
      files_modified: 1,
      files_deleted: 0,
      total_insertions: 28,
      total_deletions: 2,
    },
    changes: [
      {
        file_path: "Dockerfile",
        change_type: "added",
        insertions: 26,
        deletions: 0,
        diff: `@@ -0,0 +1,26 @@
+FROM python:3.12-slim-bookworm as builder
+WORKDIR /app
+RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev && rm -rf /var/lib/apt/lists/*
+COPY requirements.txt .
+RUN pip install --no-cache-dir --user -r requirements.txt
+
+FROM python:3.12-slim-bookworm
+WORKDIR /app
+RUN useradd -m -u 1000 appuser && apt-get update && apt-get install -y --no-install-recommends libpq5 && rm -rf /var/lib/apt/lists/*
+COPY --from=builder /root/.local /home/appuser/.local
+COPY . .
+RUN chown -R appuser:appuser /app
+USER appuser
+ENV PATH=/home/appuser/.local/bin:$PATH
+ENV PYTHONUNBUFFERED=1
+EXPOSE 8000
+CMD ["uvicorn", "apps.backend.main:app", "--host", "0.0.0.0", "--port", "8000"]`,
      },
      {
        file_path: "apps/backend/main.py",
        change_type: "modified",
        insertions: 2,
        deletions: 2,
        diff: `@@ -44,2 +44,2 @@
-if __name__ == "__main__":
-    uvicorn.run(app, host="127.0.0.1", port=8000)
+if __name__ == "__main__":
+    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))`,
      },
    ],
  };

  const toolCalls = remediationResult?.tool_calls || [
    {
      tool: "read_file",
      arguments: { path: "apps/backend/main.py" },
      output: "Scanned entrypoint; identified localhost loopback binding issue.",
      timestamp: "10:14:02",
    },
    {
      tool: "write_file",
      arguments: { path: "Dockerfile" },
      output: "Generated hardened multi-stage container build specification.",
      timestamp: "10:14:06",
    },
    {
      tool: "edit_file",
      arguments: { path: "apps/backend/main.py" },
      output: "Updated bind address to 0.0.0.0 to enable container ingress routing.",
      timestamp: "10:14:09",
    },
  ];

  const currentFile = changes.changes[activeFileIndex] || changes.changes[0];

  const handleApprove = async () => {
    setIsApproving(true);
    try {
      await deploymentsApi.approve(deploymentId, "Web User");
      setApprovedSuccess(true);
      if (onActionComplete) onActionComplete();
    } catch (err: unknown) {
      alert(`Approval failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setIsApproving(false);
    }
  };

  const handleReject = async () => {
    if (!confirm("Are you sure you want to reject the AI proposals? The pipeline will halt.")) return;
    setIsRejecting(true);
    try {
      await deploymentsApi.reject(deploymentId);
      if (onActionComplete) onActionComplete();
    } catch (err: unknown) {
      alert(`Rejection failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setIsRejecting(false);
    }
  };

  const handleRerun = async () => {
    setIsRerunning(true);
    try {
      await deploymentsApi.rerunRemediation(deploymentId);
      alert("AI Remediation triggered for a new attempt.");
      if (onActionComplete) onActionComplete();
    } catch (err: unknown) {
      alert(`Re-run failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setIsRerunning(false);
    }
  };

  const handleOpenPr = async () => {
    setIsOpeningPr(true);
    try {
      const res = await deploymentsApi.openPr(deploymentId);
      alert(`Pull request created successfully on GitHub!`);
      if (onActionComplete) onActionComplete();
    } catch (err: unknown) {
      alert(`Could not open PR: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setIsOpeningPr(false);
    }
  };

  const handleCopyDiff = () => {
    if (!currentFile) return;
    navigator.clipboard.writeText(currentFile.diff);
    setCopiedDiff(true);
    setTimeout(() => setCopiedDiff(false), 2000);
  };

  const renderDiffLines = (diffText: string) => {
    const lines = diffText.split("\n");
    return lines.map((line, idx) => {
      let bg = "bg-transparent";
      let text = "text-gray-300";
      let prefix = " ";

      if (line.startsWith("+") && !line.startsWith("+++")) {
        bg = "bg-emerald-950/40 text-emerald-300";
        prefix = "+";
      } else if (line.startsWith("-") && !line.startsWith("---")) {
        bg = "bg-rose-950/40 text-rose-300";
        prefix = "-";
      } else if (line.startsWith("@@")) {
        bg = "bg-indigo-950/30 text-indigo-300";
      }

      return (
        <div key={idx} className={`flex items-start px-3 py-0.5 font-mono text-xs ${bg}`}>
          <span className="w-8 shrink-0 select-none text-right pr-3 text-gray-600">{idx + 1}</span>
          <span className="whitespace-pre font-mono">{line}</span>
        </div>
      );
    });
  };

  return (
    <div className="space-y-6">
      {/* Header & Status Banner */}
      <div
        className={`relative overflow-hidden rounded-2xl border p-6 transition-all ${
          pipelineState === "AWAITING_APPROVAL"
            ? "border-amber-500/30 bg-[#14120e] shadow-lg shadow-amber-950/20"
            : "border-white/[0.08] bg-[#101319]"
        }`}
      >
        {/* Amber Attention Pulse if Awaiting Approval */}
        {pipelineState === "AWAITING_APPROVAL" && (
          <motion.div
            className="pointer-events-none absolute -inset-1 rounded-2xl border border-amber-500/20"
            animate={{ opacity: [0.3, 0.8, 0.3] }}
            transition={{ repeat: Infinity, duration: 2, ease: "easeInOut" }}
          />
        )}

        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-500/10 text-indigo-400">
              <Sparkles className="h-5 w-5" />
            </span>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-xl font-semibold text-white">Remediation Agent</h2>
                <span className="rounded-full border border-indigo-500/30 bg-indigo-500/10 px-2.5 py-0.5 font-mono text-xs text-indigo-300">
                  Attempt {remediationStatus?.attempt || 1} of 3
                </span>
                <span className="rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-0.5 text-xs text-gray-300">
                  {changes.summary.total_insertions} insertions, {changes.summary.total_deletions} deletions
                </span>
              </div>
              <p className="mt-1 text-sm text-gray-400">
                Autonomous code fixes generated to resolve containerization and deployment readiness defects.
              </p>
            </div>
          </div>

          {/* Action Gatekeeper Bar */}
          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={handleRerun}
              disabled={isRerunning || approvedSuccess}
              className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/[0.04] px-3.5 py-2 text-xs font-medium text-gray-300 hover:bg-white/[0.1] hover:text-white disabled:opacity-50"
            >
              <RotateCcw className={`h-3.5 w-3.5 ${isRerunning ? "animate-spin" : ""}`} />
              Re-run Agent
            </button>
            <button
              onClick={handleOpenPr}
              disabled={isOpeningPr || approvedSuccess}
              className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/[0.04] px-3.5 py-2 text-xs font-medium text-gray-300 hover:bg-white/[0.1] hover:text-white disabled:opacity-50"
            >
              <GitPullRequest className="h-3.5 w-3.5" />
              Open PR
            </button>
            <button
              onClick={handleReject}
              disabled={isRejecting || approvedSuccess}
              className="inline-flex items-center gap-1.5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-3.5 py-2 text-xs font-medium text-rose-300 hover:bg-rose-500/20 disabled:opacity-50"
            >
              <XCircle className="h-3.5 w-3.5" />
              Reject Fixes
            </button>
            <button
              onClick={handleApprove}
              disabled={isApproving || approvedSuccess}
              className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold text-white shadow-lg transition-all ${
                approvedSuccess
                  ? "bg-emerald-600 shadow-emerald-950/40"
                  : "bg-emerald-600 shadow-emerald-900/30 hover:bg-emerald-500"
              }`}
            >
              {approvedSuccess ? (
                <>
                  <Check className="h-4 w-4" />
                  Approved & Applied
                </>
              ) : isApproving ? (
                "Applying..."
              ) : (
                <>
                  <CheckCircle2 className="h-4 w-4" />
                  Approve & Continue Pipeline
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Main Grid: Tool Call Audit on Left, Diff on Right */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Tool Call Audit Timeline */}
        <div className="rounded-2xl border border-white/[0.08] bg-[#101319] p-5 lg:col-span-1">
          <div className="flex items-center justify-between border-b border-white/[0.08] pb-3">
            <span className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-gray-300">
              <Terminal className="h-4 w-4 text-cyan-400" />
              Agent Audit Stream
            </span>
            <span className="font-mono text-[10px] text-gray-500">{toolCalls.length} Actions</span>
          </div>

          <div className="mt-4 space-y-3">
            {toolCalls.map((call, idx) => (
              <div
                key={idx}
                className="relative rounded-xl border border-white/[0.05] bg-[#0c0e14] p-3 transition-all hover:border-white/10"
              >
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center gap-1.5 font-mono text-xs font-semibold text-cyan-300">
                    <span className="h-1.5 w-1.5 rounded-full bg-cyan-400" />
                    {call.tool}
                  </span>
                  <span className="font-mono text-[10px] text-gray-500">{call.timestamp || "10:14"}</span>
                </div>
                {call.arguments && (
                  <div className="mt-1.5 rounded bg-black/40 p-1.5 font-mono text-[11px] text-gray-400">
                    {JSON.stringify(call.arguments)}
                  </div>
                )}
                {call.output && (
                  <p className="mt-1.5 text-xs text-gray-300 leading-relaxed">{call.output}</p>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Diff Viewer Card */}
        <div className="flex flex-col rounded-2xl border border-white/[0.08] bg-[#101319] overflow-hidden lg:col-span-2">
          {/* File Tabs Header */}
          <div className="flex flex-wrap items-center justify-between border-b border-white/[0.08] bg-[#0c0e14] px-4 py-2.5">
            <div className="flex items-center gap-2 overflow-x-auto">
              {changes.changes.map((file, idx) => (
                <button
                  key={file.file_path}
                  onClick={() => setActiveFileIndex(idx)}
                  className={`flex items-center gap-2 rounded-lg px-3 py-1.5 font-mono text-xs transition-all ${
                    activeFileIndex === idx
                      ? "bg-white/10 text-white shadow-sm"
                      : "text-gray-400 hover:bg-white/[0.04] hover:text-gray-200"
                  }`}
                >
                  <FileCode className="h-3.5 w-3.5" />
                  <span>{file.file_path}</span>
                  <span className="rounded bg-black/40 px-1 py-0.2 text-[10px] text-emerald-400">
                    +{file.insertions}
                  </span>
                </button>
              ))}
            </div>

            <button
              onClick={handleCopyDiff}
              className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/[0.04] px-2.5 py-1 text-xs text-gray-300 hover:bg-white/[0.1]"
            >
              {copiedDiff ? <Check className="h-3 w-3 text-emerald-400" /> : <Copy className="h-3 w-3" />}
              {copiedDiff ? "Copied" : "Copy Diff"}
            </button>
          </div>

          {/* Diff Content Box */}
          <div className="overflow-x-auto bg-[#08090d] p-2 min-h-[350px] max-h-[550px] overflow-y-auto">
            {currentFile ? (
              renderDiffLines(currentFile.diff)
            ) : (
              <div className="p-8 text-center text-xs text-gray-500">No diff content available.</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

