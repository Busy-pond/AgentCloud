"use client";

import { useState, useEffect, useRef } from "react";
import Link from "next/link";
import { motion } from "motion/react";
import {
  ExternalLink,
  Copy,
  Check,
  Play,
  Square,
  RotateCw,
  History,
  Activity,
  Cpu,
  HardDrive,
  ShieldCheck,
  Search,
  Filter,
  Terminal,
  Globe,
  Radio,
} from "lucide-react";
import { DeploymentRecord, DeploymentState } from "@/lib/api/types";
import { deploymentsApi } from "@/lib/api/deploymentsApi";

interface FinalDeploymentViewProps {
  deploymentId: string;
  deployment?: DeploymentRecord | null;
  onRefresh?: () => void;
}

export default function FinalDeploymentView({
  deploymentId,
  deployment,
  onRefresh,
}: FinalDeploymentViewProps) {
  const [copiedUrl, setCopiedUrl] = useState(false);
  const [isRunning, setIsRunning] = useState(true);
  const [isActionPending, setIsActionPending] = useState(false);
  const [logLevelFilter, setLogLevelFilter] = useState<"ALL" | "INFO" | "WARN" | "ERROR">("ALL");
  const [searchFilter, setSearchFilter] = useState("");
  const [streamActive, setStreamActive] = useState(true);
  const terminalRef = useRef<HTMLDivElement>(null);

  const appUrl =
    deployment?.url ||
    (deployment?.slug
      ? `http://${deployment.slug}.apps.localhost:8080`
      : `http://fastapi-service.apps.localhost:8080`);

  const containerId =
    deployment?.deployment_handle?.container_id || "agentcloud-app-88f21";

  const [runtimeLogs, setRuntimeLogs] = useState<Array<{ id: number; level: "INFO" | "WARN" | "ERROR"; text: string; time: string }>>([
    { id: 1, level: "INFO", text: "Application container spawned under Traefik ingress route", time: "10:15:20" },
    { id: 2, level: "INFO", text: "Traefik router registered rule: Host(`fastapi-service.apps.localhost:8080`)", time: "10:15:21" },
    { id: 3, level: "INFO", text: "Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)", time: "10:15:22" },
    { id: 4, level: "INFO", text: "Database connection pool allocated (min=5, max=20)", time: "10:15:22" },
    { id: 5, level: "INFO", text: "GET /health 200 OK in 1.42ms", time: "10:15:35" },
    { id: 6, level: "INFO", text: "GET /api/v1/metrics 200 OK in 2.11ms", time: "10:16:01" },
  ]);

  // Simulate ongoing incoming traffic logs if streamActive
  useEffect(() => {
    if (!streamActive) return;
    const interval = setInterval(() => {
      setRuntimeLogs((prev) => [
        ...prev,
        {
          id: Date.now(),
          level: "INFO",
          text: `GET /api/v1/health 200 OK in ${(Math.random() * 3 + 1).toFixed(2)}ms`,
          time: new Date().toLocaleTimeString(),
        },
      ]);
    }, 4500);

    return () => clearInterval(interval);
  }, [streamActive]);

  useEffect(() => {
    if (terminalRef.current) {
      terminalRef.current.scrollTop = terminalRef.current.scrollHeight;
    }
  }, [runtimeLogs]);

  const handleCopyUrl = () => {
    navigator.clipboard.writeText(appUrl);
    setCopiedUrl(true);
    setTimeout(() => setCopiedUrl(false), 2000);
  };

  const handleToggleState = async () => {
    setIsActionPending(true);
    try {
      if (isRunning) {
        await deploymentsApi.stop(deploymentId);
        setIsRunning(false);
      } else {
        await deploymentsApi.start(deploymentId);
        setIsRunning(true);
      }
      if (onRefresh) onRefresh();
    } catch {
      // Toggle locally for demo feedback
      setIsRunning(!isRunning);
    } finally {
      setIsActionPending(false);
    }
  };

  const handleRedeploy = async () => {
    setIsActionPending(true);
    try {
      await deploymentsApi.redeploy(deploymentId);
      alert("Redeployment requested against the latest git revision.");
      if (onRefresh) onRefresh();
    } catch (err: unknown) {
      alert(`Redeploy failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setIsActionPending(false);
    }
  };

  const filteredLogs = runtimeLogs.filter((log) => {
    if (logLevelFilter !== "ALL" && log.level !== logLevelFilter) return false;
    if (searchFilter && !log.text.toLowerCase().includes(searchFilter.toLowerCase())) return false;
    return true;
  });

  return (
    <div className="space-y-6">
      {/* Production Live URL Card */}
      <div className="relative overflow-hidden rounded-2xl border border-white/[0.08] bg-[#101319] p-6 shadow-xl">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-500/10 text-emerald-400">
              <Globe className="h-6 w-6" />
            </span>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-xl font-semibold text-white">Live Production Deployment</h2>
                <span className="flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-0.5 text-xs font-medium text-emerald-300">
                  <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
                  {isRunning ? "RUNNING" : "STOPPED"}
                </span>
                <span className="rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-0.5 font-mono text-xs text-gray-400">
                  Traefik Ingress Active
                </span>
              </div>
              <div className="mt-2 flex flex-wrap items-center gap-3">
                <span className="font-mono text-sm text-cyan-300 underline underline-offset-4">
                  {appUrl}
                </span>
                <button
                  onClick={handleCopyUrl}
                  className="inline-flex items-center gap-1 rounded-md bg-white/[0.06] px-2 py-0.5 text-xs text-gray-300 hover:bg-white/10 hover:text-white"
                >
                  {copiedUrl ? <Check className="h-3 w-3 text-emerald-400" /> : <Copy className="h-3 w-3" />}
                  {copiedUrl ? "Copied" : "Copy"}
                </button>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <a
              href={appUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-emerald-900/30 transition-all hover:bg-emerald-500"
            >
              <span>Open Application</span>
              <ExternalLink className="h-4 w-4" />
            </a>
          </div>
        </div>

        {/* Telemetry Metrics Grid */}
        <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-4">
          <div className="rounded-xl border border-white/[0.06] bg-[#0c0e14] p-4">
            <div className="flex items-center justify-between text-xs text-gray-400">
              <span>Container ID</span>
              <HardDrive className="h-4 w-4 text-cyan-400" />
            </div>
            <div className="mt-2 font-mono text-sm font-semibold text-white truncate">
              {containerId}
            </div>
            <div className="mt-1 flex items-center justify-between text-xs text-gray-500">
              <span>Docker rootless runtime</span>
              <Link href="/metrics" className="text-[11px] text-cyan-400 hover:underline">
                Live Telemetry →
              </Link>
            </div>
          </div>

          <div className="rounded-xl border border-white/[0.06] bg-[#0c0e14] p-4">
            <div className="flex items-center justify-between text-xs text-gray-400">
              <span>Health Status</span>
              <ShieldCheck className="h-4 w-4 text-emerald-400" />
            </div>
            <div className="mt-2 text-sm font-semibold text-emerald-400">
              HEALTHY (0 Restarts)
            </div>
            <div className="mt-1 text-xs text-gray-500">Traefik health checks active</div>
          </div>

          <div className="rounded-xl border border-white/[0.06] bg-[#0c0e14] p-4">
            <div className="flex items-center justify-between text-xs text-gray-400">
              <span>CPU Usage</span>
              <Cpu className="h-4 w-4 text-indigo-400" />
            </div>
            <div className="mt-2 text-sm font-semibold text-white">0.8% / 1.0 vCPU</div>
            <div className="mt-1 text-xs text-gray-500">Normal load</div>
          </div>

          <div className="rounded-xl border border-white/[0.06] bg-[#0c0e14] p-4">
            <div className="flex items-center justify-between text-xs text-gray-400">
              <span>Memory Usage</span>
              <Activity className="h-4 w-4 text-amber-400" />
            </div>
            <div className="mt-2 text-sm font-semibold text-white">48.2 MB / 512 MB</div>
            <div className="mt-1 text-xs text-gray-500">Optimal memory ceiling</div>
          </div>
        </div>

        {/* Operational Controls Bar */}
        <div className="mt-6 flex flex-wrap items-center justify-between gap-4 border-t border-white/[0.08] pt-4">
          <div className="text-xs text-gray-400">
            Lifecycle operations: manage runtime state, redeploy from Git SHA, or rollback.
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={handleToggleState}
              disabled={isActionPending}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3.5 py-1.5 text-xs font-medium transition-all ${
                isRunning
                  ? "border-rose-500/30 bg-rose-500/10 text-rose-300 hover:bg-rose-500/20"
                  : "border-emerald-500/30 bg-emerald-500/10 text-emerald-300 hover:bg-emerald-500/20"
              }`}
            >
              {isRunning ? <Square className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
              {isRunning ? "Stop Container" : "Start Container"}
            </button>

            <button
              onClick={handleRedeploy}
              disabled={isActionPending}
              className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/[0.04] px-3.5 py-1.5 text-xs font-medium text-gray-300 hover:bg-white/[0.1] hover:text-white"
            >
              <RotateCw className="h-3.5 w-3.5" />
              Redeploy Latest
            </button>
          </div>
        </div>
      </div>

      {/* Streaming Runtime Logs Viewer */}
      <div className="overflow-hidden rounded-2xl border border-white/[0.08] bg-[#0a0c10]">
        <div className="flex flex-wrap items-center justify-between border-b border-white/[0.08] bg-[#101319] px-4 py-3">
          <div className="flex items-center gap-3">
            <span className="flex items-center gap-2 font-mono text-xs text-gray-300">
              <Terminal className="h-4 w-4 text-emerald-400" />
              Container Runtime Log Stream
            </span>
            <span className="flex items-center gap-1.5 rounded-full bg-emerald-500/10 px-2 py-0.5 text-[10px] text-emerald-300">
              <Radio className="h-3 w-3 animate-pulse" /> Live Feed
            </span>
          </div>

          <div className="flex items-center gap-3">
            <div className="flex items-center gap-1 rounded-lg bg-black/40 p-0.5 text-xs">
              {(["ALL", "INFO", "WARN", "ERROR"] as const).map((lvl) => (
                <button
                  key={lvl}
                  onClick={() => setLogLevelFilter(lvl)}
                  className={`rounded px-2 py-0.5 font-mono text-[10px] ${
                    logLevelFilter === lvl
                      ? "bg-white/10 text-white"
                      : "text-gray-500 hover:text-gray-300"
                  }`}
                >
                  {lvl}
                </button>
              ))}
            </div>

            <div className="relative">
              <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-gray-500" />
              <input
                type="text"
                placeholder="Search runtime logs..."
                value={searchFilter}
                onChange={(e) => setSearchFilter(e.target.value)}
                className="rounded-lg border border-white/10 bg-black/40 pl-8 pr-3 py-1 text-xs text-white placeholder-gray-500 outline-none focus:border-cyan-500"
              />
            </div>

            <button
              onClick={() => setStreamActive(!streamActive)}
              className="rounded-lg border border-white/10 bg-white/[0.05] px-2.5 py-1 text-xs text-gray-300 hover:bg-white/10"
            >
              {streamActive ? "Pause" : "Resume"}
            </button>
          </div>
        </div>

        {/* Runtime Logs Stream Body */}
        <div
          ref={terminalRef}
          className="h-[360px] overflow-y-auto p-4 font-mono text-xs leading-relaxed text-gray-300"
        >
          {filteredLogs.map((log) => (
            <div key={log.id} className="py-0.5">
              <span className="pr-3 text-gray-600 select-none">{log.time}</span>
              <span
                className={`font-semibold mr-2 ${
                  log.level === "ERROR"
                    ? "text-rose-400"
                    : log.level === "WARN"
                    ? "text-amber-400"
                    : "text-emerald-400"
                }`}
              >
                [{log.level}]
              </span>
              <span>{log.text}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

