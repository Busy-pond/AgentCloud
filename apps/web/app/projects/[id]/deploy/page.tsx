
"use client";

import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import Navbar from "@/components/layout/Navbar";

type LogType = "info" | "success" | "warning" | "error";

type Log = {
  time: string;
  message: string;
  type: LogType;
};

type DeploymentStatus =
  | "Idle"
  | "Running"
  | "Success"
  | "Failed"
  | "Cancelled";

type DeploymentRecord = {
  id: string;
  environment: string;
  branch: string;
  status: DeploymentStatus;
  date: string;
  duration: string;
  url: string;
};

const stages = [
  "Initializing deployment",
  "Preparing build environment",
  "Installing dependencies",
  "Building application",
  "Running deployment checks",
  "Starting sandbox",
  "Finalizing deployment",
];

const deploymentSteps: {
  progress: number;
  message: string;
  type: LogType;
}[] = [
  { progress: 8, message: "Initializing deployment environment...", type: "info" },
  { progress: 16, message: "Build environment successfully initialized.", type: "success" },
  { progress: 24, message: "Resolving project dependencies...", type: "info" },
  { progress: 32, message: "Installing project dependencies...", type: "info" },
  { progress: 40, message: "Dependencies installed successfully.", type: "success" },
  { progress: 48, message: "Starting production build...", type: "info" },
  { progress: 56, message: "Compiling application modules...", type: "info" },
  { progress: 64, message: "Build completed successfully.", type: "success" },
  { progress: 72, message: "Running deployment checks...", type: "info" },
  { progress: 80, message: "Deployment checks completed.", type: "success" },
  { progress: 88, message: "Initializing sandbox environment...", type: "info" },
  { progress: 96, message: "Sandbox preview is ready.", type: "success" },
  { progress: 100, message: "Deployment workflow completed.", type: "success" },
];

const logStyles: Record<LogType, string> = {
  info: "text-[#a5b4fc]",
  success: "text-emerald-300",
  warning: "text-amber-300",
  error: "text-rose-300",
};

const statusStyles: Record<DeploymentStatus, string> = {
  Idle: "border-white/10 bg-white/[0.035] text-[#929aaa]",
  Running: "border-amber-400/20 bg-amber-400/10 text-amber-300",
  Success: "border-emerald-400/20 bg-emerald-400/10 text-emerald-300",
  Failed: "border-rose-400/20 bg-rose-400/10 text-rose-300",
  Cancelled: "border-orange-400/20 bg-orange-400/10 text-orange-300",
};

const initialLogs: Log[] = [
  {
    time: "--:--:--",
    message: "AgentCloud deployment workspace initialized.",
    type: "info",
  },
  {
    time: "--:--:--",
    message: "Waiting for deployment to start...",
    type: "warning",
  },
];

function getTime() {
  return new Date().toLocaleTimeString("en-GB", {
    hour12: false,
  });
}

function getDuration(start: number) {
  return `${Math.max(1, Math.round((Date.now() - start) / 1000))}s`;
}

function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <p className="font-mono text-[10px] tracking-[0.22em] text-[#899bff]">
      {children}
    </p>
  );
}

function SummaryCard({
  label,
  value,
  description,
}: {
  label: string;
  value: string | number;
  description: string;
}) {
  return (
    <div className="rounded-2xl border border-white/[0.09] bg-[#0e1014] p-5">
      <p className="font-serif text-sm text-[#929aaa]">{label}</p>
      <p className="mt-4 font-serif text-3xl font-semibold text-white">
        {value}
      </p>
      <p className="mt-2 font-serif text-xs text-[#687182]">
        {description}
      </p>
    </div>
  );
}

function DeployContent() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;

  const [environment, setEnvironment] = useState("Production");
  const [branch, setBranch] = useState("main");

  const [status, setStatus] = useState<DeploymentStatus>("Idle");
  const [progress, setProgress] = useState(0);
  const [activeStage, setActiveStage] = useState(-1);
  const [logs, setLogs] = useState<Log[]>(initialLogs);
  const [history, setHistory] = useState<DeploymentRecord[]>([]);
  const [deploymentUrl, setDeploymentUrl] = useState("");
  const [realDeploymentUrl, setRealDeploymentUrl] = useState("");
  const [showHistory, setShowHistory] = useState(false);
  const [copied, setCopied] = useState(false);
  const [failureTest, setFailureTest] = useState(false);

  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const startedAtRef = useRef<number>(0);
  const attemptRef = useRef(0);

  const storageKey = `agentcloud-deploy-history-${projectId}`;

  const isDeploying = status === "Running";
  const deploymentComplete = status === "Success";

  const completedStages = useMemo(() => {
    if (status === "Success") return stages.length;
    if (status === "Running") return Math.floor((progress / 100) * stages.length);
    return Math.max(0, activeStage);
  }, [status, progress, activeStage]);

  useEffect(() => {
    try {
      const saved = localStorage.getItem(storageKey);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (Array.isArray(parsed)) setHistory(parsed);
      }
    } catch {
      setHistory([]);
    }
  }, [storageKey]);

  useEffect(() => {
    localStorage.setItem(storageKey, JSON.stringify(history));
  }, [history, storageKey]);

  const addLog = useCallback((message: string, type: LogType = "info") => {
    setLogs((previous) => [
      ...previous,
      { time: getTime(), message, type },
    ]);
  }, []);

  const stopInterval = useCallback(() => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  }, []);

  const saveHistory = useCallback(
    (
      finalStatus: DeploymentStatus,
      url = "",
      duration = "0s"
    ) => {
      const record: DeploymentRecord = {
        id: `${Date.now()}-${attemptRef.current}`,
        environment,
        branch,
        status: finalStatus,
        date: new Date().toLocaleString(),
        duration,
        url,
      };

      setHistory((previous) => [record, ...previous].slice(0, 20));
    },
    [environment, branch]
  );

  const finishDeployment = useCallback(
    (finalStatus: DeploymentStatus) => {
      stopInterval();

      const duration = getDuration(startedAtRef.current);

      setStatus(finalStatus);

      if (finalStatus === "Success") {
        setProgress(100);
        setActiveStage(stages.length);
        addLog("Deployment workflow completed.", "success");

        // This is a demonstration URL, not a real hosted deployment.
        const demoUrl = `https://demo-${projectId}.agentcloud.example`;
        setDeploymentUrl(demoUrl);
        saveHistory(finalStatus, demoUrl, duration);
      } else if (finalStatus === "Failed") {
        addLog("Deployment failed. Check the logs and retry.", "error");
        saveHistory(finalStatus, "", duration);
      } else {
        addLog("Deployment was cancelled by the user.", "warning");
        saveHistory(finalStatus, "", duration);
      }
    },
    [addLog, projectId, saveHistory, stopInterval]
  );

  const startDeployment = useCallback(() => {
    if (isDeploying || !branch.trim()) return;

    stopInterval();

    attemptRef.current += 1;
    startedAtRef.current = Date.now();

    setProgress(0);
    setActiveStage(0);
    setStatus("Running");
    setDeploymentUrl("");
    setRealDeploymentUrl("");
    setCopied(false);
    setLogs([
      {
        time: getTime(),
        message: `Starting ${environment.toLowerCase()} deployment...`,
        type: "info",
      },
    ]);

    let step = 0;

    intervalRef.current = setInterval(() => {
      if (failureTest && step === 6) {
        addLog("Build process returned an error.", "error");
        finishDeployment("Failed");
        return;
      }

      const current = deploymentSteps[step];

      if (!current) {
        finishDeployment("Success");
        return;
      }

      setProgress(current.progress);
      setActiveStage(
        Math.min(
          Math.floor((current.progress / 100) * stages.length),
          stages.length - 1
        )
      );

      addLog(current.message, current.type);

      step += 1;

      if (step >= deploymentSteps.length) {
        finishDeployment("Success");
      }
    }, 700);
  }, [
    addLog,
    environment,
    failureTest,
    finishDeployment,
    isDeploying,
    branch,
    stopInterval,
  ]);

  const cancelDeployment = () => {
    if (!isDeploying) return;

    finishDeployment("Cancelled");
  };

  const resetDeployment = () => {
    stopInterval();
    setStatus("Idle");
    setProgress(0);
    setActiveStage(-1);
    setLogs(initialLogs);
    setDeploymentUrl("");
    setRealDeploymentUrl("");
    setCopied(false);
  };

  const copyUrl = async () => {
    if (!deploymentUrl) return;

    try {
      await navigator.clipboard.writeText(deploymentUrl);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      addLog("Could not access clipboard. Copy the URL manually.", "warning");
    }
  };

  const deleteHistory = () => {
    setHistory([]);
  };

  useEffect(() => {
    return () => stopInterval();
  }, [stopInterval]);

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#080a0d] text-white">
      <div className="pointer-events-none absolute -left-40 top-40 h-[450px] w-[450px] rounded-full bg-[#102b38]/20 blur-[140px]" />
      <div className="pointer-events-none absolute -right-20 top-[35%] h-[400px] w-[400px] rounded-full bg-[#26346c]/15 blur-[140px]" />

      <div className="relative z-10 mx-auto max-w-[1440px] px-6 pb-20 sm:px-10 lg:px-16">
        <Navbar />

        <div className="mt-7 flex items-center justify-between gap-4">
          <Link
            href={`/projects/${projectId}/fixes`}
            className="font-serif text-sm text-[#c3c9d8] transition hover:text-white"
          >
            â† Back to AI fixes
          </Link>

          <span className="rounded-full border border-white/10 px-4 py-2 font-serif text-xs text-[#929aaa]">
            DEPLOYMENT WORKSPACE
          </span>
        </div>

        {/* Header */}
        <section className="pb-10 pt-16 sm:pt-20">
          <div className="mb-7 inline-flex items-center gap-3 rounded-full border border-white/10 bg-white/[0.035] px-5 py-3 font-serif text-xs tracking-[0.16em] text-[#c3c9d8]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#a5b4fc]" />
            YOUR WORKSPACE
            <span className="text-[#525b70]">/</span>
            DEPLOYMENT
          </div>

          <SectionLabel>BUILD AND RELEASE</SectionLabel>

          <h1
            className="mt-5 text-2xl font-bold uppercase leading-[1.8] text-white sm:text-3xl"
            style={{ fontFamily: "'Press Start 2P', monospace" }}
          >
            GO LIVE<span className="text-[#a5b4fc]">.</span>
          </h1>

          <p className="mt-6 max-w-2xl font-serif text-base leading-8 text-[#a0a7b5]">
            Configure your deployment, monitor the build process, and inspect
            your application inside an isolated sandbox preview.
          </p>
        </section>

        {/* Demo notice */}
        <section className="mb-8 rounded-2xl border border-amber-400/20 bg-amber-400/[0.05] p-5">
          <div className="flex items-start gap-3">
            <span className="mt-0.5 text-amber-300">â—</span>
            <div>
              <p className="font-serif text-sm font-medium text-amber-200">
                Frontend simulation mode
              </p>
              <p className="mt-2 font-serif text-xs leading-6 text-[#929aaa]">
                Deployment progress, logs, history, and sandbox states are
                simulated and stored locally. Actual builds, containers,
                application previews, and hosting require backend and deployment
                provider integration.
              </p>
            </div>
          </div>
        </section>

        {/* Configuration */}
        <section className="mb-10 rounded-[22px] border border-white/[0.09] bg-[#0e1014] p-6 sm:p-8">
          <div className="mb-7">
            <SectionLabel>DEPLOYMENT CONFIGURATION</SectionLabel>
            <h2 className="mt-3 font-serif text-2xl font-semibold">
              Configure your release
            </h2>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            <div>
              <label className="font-serif text-xs text-[#929aaa]">
                Environment
              </label>
              <select
                value={environment}
                onChange={(event) => setEnvironment(event.target.value)}
                disabled={isDeploying}
                className="mt-3 w-full rounded-xl border border-white/10 bg-[#080a0d] px-4 py-3.5 font-serif text-sm text-white outline-none focus:border-[#899bff]/50 disabled:opacity-50"
              >
                <option value="Production">Production</option>
                <option value="Preview">Preview</option>
                <option value="Development">Development</option>
              </select>
            </div>

            <div>
              <label className="font-serif text-xs text-[#929aaa]">
                Deployment branch
              </label>
              <input
                value={branch}
                onChange={(event) => setBranch(event.target.value)}
                disabled={isDeploying}
                placeholder="main"
                className="mt-3 w-full rounded-xl border border-white/10 bg-[#080a0d] px-4 py-3.5 font-serif text-sm text-white outline-none placeholder:text-[#626c7e] focus:border-[#899bff]/50 disabled:opacity-50"
              />
            </div>
          </div>

          <div className="mt-7 rounded-xl border border-white/[0.07] bg-white/[0.02] p-4">
            <label className="flex cursor-pointer items-center gap-3">
              <input
                type="checkbox"
                checked={failureTest}
                onChange={(event) => setFailureTest(event.target.checked)}
                disabled={isDeploying}
                className="h-4 w-4 accent-[#899bff]"
              />
              <span className="font-serif text-xs text-[#c3c9d8]">
                Test failure state (demo only)
              </span>
            </label>
            <p className="mt-2 pl-7 font-serif text-[11px] leading-5 text-[#737d90]">
              Simulates a build failure so you can test the error and retry UI.
            </p>
          </div>

          <div className="mt-7 flex flex-col justify-between gap-5 border-t border-white/[0.08] pt-6 sm:flex-row sm:items-center">
            <div>
              <p className="font-serif text-sm text-white">
                {status === "Success"
                  ? "Deployment simulation completed"
                  : status === "Running"
                    ? "Deployment in progress..."
                    : status === "Failed"
                      ? "Deployment failed"
                      : status === "Cancelled"
                        ? "Deployment cancelled"
                        : "Ready to initialize deployment"}
              </p>
              <p className="mt-2 font-serif text-xs text-[#737d90]">
                Environment: {environment} Â· Branch: {branch || "Not specified"}
              </p>
            </div>

            <div className="flex flex-wrap gap-3">
              {isDeploying ? (
                <button
                  onClick={cancelDeployment}
                  className="rounded-full border border-rose-400/30 px-6 py-3.5 font-serif text-sm text-rose-300 transition hover:bg-rose-400/10"
                >
                  Cancel deployment
                </button>
              ) : (
                <button
                  onClick={startDeployment}
                  disabled={!branch.trim()}
                  className="rounded-full bg-white px-7 py-3.5 font-serif text-sm font-semibold text-black transition hover:bg-[#dce3ff] disabled:cursor-not-allowed disabled:opacity-40"
                >
                  {status === "Success"
                    ? "Deploy again â†»"
                    : status === "Failed" || status === "Cancelled"
                      ? "Retry deployment â†»"
                      : "Start deployment â†—"}
                </button>
              )}

              {status !== "Idle" && !isDeploying && (
                <button
                  onClick={resetDeployment}
                  className="rounded-full border border-white/15 px-5 py-3.5 font-serif text-xs text-white transition hover:bg-white/[0.05]"
                >
                  Reset
                </button>
              )}
            </div>
          </div>
        </section>

        {/* Summary */}
        <section className="mb-10 grid grid-cols-2 gap-4 lg:grid-cols-4">
          <SummaryCard
            label="Current progress"
            value={`${progress}%`}
            description="Build completion"
          />
          <SummaryCard
            label="Deployment status"
            value={status}
            description="Current release state"
          />
          <SummaryCard
            label="Total deployments"
            value={history.length}
            description="Saved in this browser"
          />
          <SummaryCard
            label="Successful builds"
            value={history.filter((item) => item.status === "Success").length}
            description="Completed simulations"
          />
        </section>

        {/* Progress and stages */}
        <section className="mb-10 rounded-[22px] border border-white/[0.09] bg-[#0e1014] p-6 sm:p-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <SectionLabel>BUILD PIPELINE</SectionLabel>
              <h2 className="mt-3 font-serif text-2xl font-semibold">
                Deployment progress
              </h2>
            </div>

            <span
              className={`rounded-full border px-4 py-2 font-serif text-xs ${statusStyles[status]}`}
            >
              {status}
            </span>
          </div>

          <div className="mt-8 flex items-end justify-between">
            <p className="font-serif text-sm text-[#929aaa]">
              Overall completion
            </p>
            <p className="font-mono text-2xl text-white">{progress}%</p>
          </div>

          <div className="mt-4 h-2 overflow-hidden rounded-full bg-white/[0.07]">
            <div
              className="h-full rounded-full bg-gradient-to-r from-[#6978e9] to-[#a5b4fc] transition-all duration-500"
              style={{ width: `${progress}%` }}
            />
          </div>

          <div className="mt-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {stages.map((stage, index) => {
              const completed =
                status === "Success" || index < completedStages;
              const active =
                isDeploying && index === completedStages;

              return (
                <div
                  key={stage}
                  className={`rounded-xl border p-4 transition ${
                    completed
                      ? "border-emerald-400/20 bg-emerald-400/[0.05]"
                      : active
                        ? "border-[#899bff]/30 bg-[#899bff]/[0.07]"
                        : "border-white/[0.07] bg-white/[0.015]"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-[10px] text-[#737d90]">
                      STEP {String(index + 1).padStart(2, "0")}
                    </span>
                    <span
                      className={
                        completed
                          ? "text-emerald-300"
                          : active
                            ? "text-[#a5b4fc]"
                            : "text-[#525b70]"
                      }
                    >
                      {completed ? "âœ“" : active ? "â—" : "â—‹"}
                    </span>
                  </div>

                  <p className="mt-4 font-serif text-xs leading-5 text-[#c3c9d8]">
                    {stage}
                  </p>
                </div>
              );
            })}
          </div>
        </section>

        {/* Logs and sandbox */}
        <section className="mb-10">
          <div className="mb-6">
            <SectionLabel>RUNTIME MONITORING</SectionLabel>
            <h2 className="mt-3 font-serif text-2xl font-semibold">
              Build logs & sandbox
            </h2>
            <p className="mt-2 font-serif text-sm text-[#8992a2]">
              Monitor the deployment output alongside the application preview.
            </p>
          </div>

          <div className="grid gap-5 xl:grid-cols-2">
            {/* Logs */}
            <div className="overflow-hidden rounded-[22px] border border-white/[0.09] bg-[#0e1014]">
              <div className="flex items-center justify-between border-b border-white/[0.08] px-5 py-4">
                <div className="flex items-center gap-3">
                  <div className="flex gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-full bg-rose-400" />
                    <span className="h-2.5 w-2.5 rounded-full bg-amber-400" />
                    <span className="h-2.5 w-2.5 rounded-full bg-emerald-400" />
                  </div>
                  <p className="font-mono text-[10px] tracking-wider text-[#929aaa]">
                    DEPLOYMENT LOGS
                  </p>
                </div>
                <span className="font-mono text-[9px] text-[#737d90]">
                  TERMINAL
                </span>
              </div>

              <div className="h-[380px] overflow-y-auto bg-[#080a0d] p-5">
                {logs.map((log, index) => (
                  <div
                    key={`${log.time}-${index}`}
                    className="mb-3 flex items-start gap-3 font-mono text-[10px] leading-6"
                  >
                    <span className="shrink-0 text-[#525b70]">
                      {log.time}
                    </span>
                    <span className={logStyles[log.type]}>
                      {log.type === "success"
                        ? "âœ“"
                        : log.type === "warning"
                          ? "!"
                          : log.type === "error"
                            ? "Ã—"
                            : "â€º"}{" "}
                      {log.message}
                    </span>
                  </div>
                ))}

                {isDeploying && (
                  <p className="animate-pulse font-mono text-xs text-[#a5b4fc]">
                    â–Œ
                  </p>
                )}
              </div>
            </div>

            {/* Sandbox */}
            <div className="overflow-hidden rounded-[22px] border border-white/[0.09] bg-[#0e1014]">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.08] px-5 py-4">
                <div className="flex items-center gap-3">
                  <span
                    className={`h-2 w-2 rounded-full ${
                      deploymentComplete
                        ? "bg-emerald-400"
                        : isDeploying
                          ? "animate-pulse bg-amber-400"
                          : "bg-[#737d90]"
                    }`}
                  />
                  <p className="font-mono text-[10px] tracking-wider text-[#929aaa]">
                    SANDBOX PREVIEW
                  </p>
                </div>
                <span className="rounded-full border border-white/10 px-3 py-1 font-serif text-[9px] text-[#737d90]">
                  Isolated preview Â· Demo
                </span>
              </div>

              {/* Browser toolbar */}
              <div className="flex items-center gap-2 border-b border-white/[0.07] bg-[#0b0d11] p-3">
                <div className="flex gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-rose-400/70" />
                  <span className="h-2 w-2 rounded-full bg-amber-400/70" />
                  <span className="h-2 w-2 rounded-full bg-emerald-400/70" />
                </div>
                <div className="min-w-0 flex-1 truncate rounded-lg border border-white/[0.07] bg-[#080a0d] px-3 py-2 font-mono text-[9px] text-[#737d90]">
                  {realDeploymentUrl || deploymentUrl || "agentcloud://sandbox-preview"}
                </div>
                <span className="font-mono text-[10px] text-[#737d90]">
                  â†»
                </span>
              </div>

              <div className="flex h-[330px] flex-col items-center justify-center bg-[#080a0d] p-6 text-center">
                {deploymentComplete ? (
                  <>
                    <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-emerald-400/20 bg-emerald-400/10 text-2xl text-emerald-300">
                      âœ“
                    </div>
                    <h3 className="mt-6 font-serif text-xl font-semibold text-white">
                      Sandbox initialized
                    </h3>
                    <p className="mt-3 max-w-xs font-serif text-sm leading-6 text-[#929aaa]">
                      The deployment simulation has completed. A real
                      application preview will appear here when the sandbox
                      runtime is connected.
                    </p>
                  </>
                ) : status === "Failed" ? (
                  <>
                    <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-rose-400/20 bg-rose-400/10 text-2xl text-rose-300">
                      Ã—
                    </div>
                    <h3 className="mt-6 font-serif text-xl font-semibold">
                      Build failed
                    </h3>
                    <p className="mt-3 max-w-xs font-serif text-sm text-[#929aaa]">
                      The sandbox could not be initialized. Check the build
                      logs and retry.
                    </p>
                  </>
                ) : status === "Cancelled" ? (
                  <>
                    <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-orange-400/20 bg-orange-400/10 text-2xl text-orange-300">
                      !
                    </div>
                    <h3 className="mt-6 font-serif text-xl font-semibold">
                      Deployment cancelled
                    </h3>
                    <p className="mt-3 max-w-xs font-serif text-sm text-[#929aaa]">
                      Start another deployment when you are ready.
                    </p>
                  </>
                ) : isDeploying ? (
                  <>
                    <div className="h-12 w-12 animate-spin rounded-full border-2 border-white/10 border-t-[#a5b4fc]" />
                    <h3 className="mt-6 font-serif text-lg font-semibold">
                      Preparing sandbox
                    </h3>
                    <p className="mt-3 font-serif text-sm text-[#929aaa]">
                      Waiting for the build pipeline...
                    </p>
                  </>
                ) : (
                  <>
                    <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-white/10 bg-white/[0.04] text-2xl text-[#a5b4fc]">
                      â—«
                    </div>
                    <h3 className="mt-6 font-serif text-lg font-semibold">
                      Preview will appear here
                    </h3>
                    <p className="mt-3 max-w-xs font-serif text-sm leading-6 text-[#929aaa]">
                      Start a deployment to initialize the sandbox preview
                      panel.
                    </p>
                  </>
                )}
              </div>
            </div>
          </div>
        </section>

        {/* Deployment URL */}
        <section className="mb-10 rounded-[22px] border border-white/[0.09] bg-[#0e1014] p-6 sm:p-8">
          <SectionLabel>PUBLIC DEPLOYMENT URL</SectionLabel>
          <h2 className="mt-3 font-serif text-2xl font-semibold">
            Deployment destination
          </h2>

          {deploymentComplete && deploymentUrl ? (
            <>
              <p className="mt-3 font-serif text-sm leading-7 text-[#929aaa]">
                Your demo deployment has completed. This is a placeholder URL
                for the frontend simulation, not a publicly hosted application.
              </p>

              <div className="mt-6 flex flex-col gap-3 rounded-xl border border-white/10 bg-[#080a0d] p-4 sm:flex-row sm:items-center">
                <p className="min-w-0 flex-1 break-all font-mono text-xs text-[#a5b4fc]">
                  {deploymentUrl}
                </p>
                <button
                  onClick={copyUrl}
                  className="shrink-0 rounded-full border border-white/15 px-5 py-2.5 font-serif text-xs text-white transition hover:bg-white/[0.05]"
                >
                  {copied ? "âœ“ Copied" : "Copy URL"}
                </button>
              </div>

              {realDeploymentUrl && (
                <a
                  href={realDeploymentUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-5 inline-flex rounded-full bg-white px-6 py-3 font-serif text-xs font-semibold text-black transition hover:bg-[#dce3ff]"
                >
                  Open live preview â†—
                </a>
              )}
            </>
          ) : (
            <p className="mt-3 font-serif text-sm leading-7 text-[#929aaa]">
              A deployment URL will be displayed here after a successful
              deployment. The actual public URL requires hosting provider
              integration.
            </p>
          )}
        </section>

        {/* Deployment history */}
        <section className="mb-10 overflow-hidden rounded-[22px] border border-white/[0.09] bg-[#0e1014]">
          <button
            onClick={() => setShowHistory(!showHistory)}
            className="flex w-full items-center justify-between gap-4 p-6 text-left sm:p-8"
          >
            <div>
              <SectionLabel>DEPLOYMENT RECORDS</SectionLabel>
              <h2 className="mt-3 font-serif text-2xl font-semibold">
                Deployment history
              </h2>
              <p className="mt-2 font-serif text-xs text-[#737d90]">
                {history.length} saved deployment records
              </p>
            </div>
            <span className="text-xl text-[#a5b4fc]">
              {showHistory ? "âˆ’" : "+"}
            </span>
          </button>

          {showHistory && (
            <div className="border-t border-white/[0.08] p-5 sm:p-8">
              {history.length === 0 ? (
                <div className="py-10 text-center">
                  <p className="font-serif text-sm text-[#929aaa]">
                    No deployment history yet.
                  </p>
                  <p className="mt-2 font-serif text-xs text-[#737d90]">
                    Your deployment attempts will appear here.
                  </p>
                </div>
              ) : (
                <>
                  <div className="space-y-3">
                    {history.map((record) => (
                      <div
                        key={record.id}
                        className="flex flex-col justify-between gap-4 rounded-xl border border-white/[0.07] bg-white/[0.02] p-4 sm:flex-row sm:items-center"
                      >
                        <div className="min-w-0">
                          <div className="flex flex-wrap items-center gap-3">
                            <p className="font-serif text-sm font-medium text-white">
                              {record.environment} deployment
                            </p>
                            <span
                              className={`rounded-full border px-3 py-1 font-serif text-[10px] ${statusStyles[record.status]}`}
                            >
                              {record.status}
                            </span>
                          </div>
                          <p className="mt-2 font-mono text-[10px] text-[#737d90]">
                            Branch: {record.branch} Â· Duration: {record.duration}
                          </p>
                          <p className="mt-1 font-serif text-[10px] text-[#626c7e]">
                            {record.date}
                          </p>
                        </div>
                        {record.url && (
                          <button
                            onClick={async () => {
                              try {
                                await navigator.clipboard.writeText(record.url);
                                setCopied(true);
                                window.setTimeout(() => setCopied(false), 2000);
                              } catch {
                                addLog("Unable to copy history URL.", "warning");
                              }
                            }}
                            className="shrink-0 rounded-full border border-white/15 px-4 py-2 font-serif text-xs text-[#a5b4fc] transition hover:bg-white/[0.05]"
                          >
                            Copy demo URL
                          </button>
                        )}
                      </div>
                    ))}
                  </div>

                  <button
                    onClick={deleteHistory}
                    className="mt-6 font-serif text-xs text-rose-300 transition hover:text-rose-200"
                  >
                    Clear deployment history
                  </button>
                </>
              )}
            </div>
          )}
        </section>

        {/* Final workflow */}
        <section className="rounded-[22px] border border-[#899bff]/20 bg-gradient-to-br from-[#111522] to-[#0e1014] p-6 sm:p-8">
          <SectionLabel>DEPLOYMENT WORKFLOW</SectionLabel>
          <h2 className="mt-3 font-serif text-2xl font-semibold">
            Manage your project
          </h2>
          <p className="mt-3 max-w-2xl font-serif text-sm leading-7 text-[#929aaa]">
            Return to your project workspace to review code findings, manage
            settings, or continue working on your application.
          </p>

          <div className="mt-7 flex flex-wrap gap-3">
            <Link
              href={`/projects/${projectId}/fixes`}
              className="rounded-full border border-white/15 px-6 py-3 font-serif text-xs text-white transition hover:bg-white/[0.05]"
            >
              â† AI fixes
            </Link>
            <Link
              href={`/projects/${projectId}`}
              className="rounded-full bg-white px-6 py-3 font-serif text-xs font-semibold text-black transition hover:bg-[#dce3ff]"
            >
              Back to project â†—
            </Link>
          </div>
        </section>

        <footer className="mt-16 border-t border-white/[0.08] pt-6">
          <p className="font-serif text-xs text-[#687182]">
            AgentCloud â€” Build. Analyze. Deploy. All in one place.
          </p>
        </footer>
      </div>
    </main>
  );
}

export default function DeployPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen flex items-center justify-center bg-[#080b14] text-white">
          Loading deployment...
        </div>
      }
    >
      <DeployContent />
    </Suspense>
  );
}

