"use client";

import { useState } from "react";
import Link from "next/link";
import {
  Activity,
  Server,
  Cpu,
  Users,
  FolderGit2,
  Search,
  ShieldCheck,
  Terminal,
} from "lucide-react";
import Navbar from "@/components/layout/Navbar";
import StatusBadge from "@/components/ui/StatusBadge";
import ServerObservabilityDashboard from "@/components/observability/ServerObservabilityDashboard";

type UserRecord = {
  id: number;
  name: string;
  email: string;
  role: "Admin" | "Developer";
  projects: number;
  status: "Active" | "Inactive";
};

const users: UserRecord[] = [
  { id: 1, name: "Srishti Sinha", email: "srishti@example.com", role: "Admin", projects: 5, status: "Active" },
  { id: 2, name: "Anushka Gahlowt", email: "anushka@example.com", role: "Developer", projects: 3, status: "Active" },
  { id: 3, name: "Shaivi Pandey", email: "shaivi@example.com", role: "Developer", projects: 4, status: "Active" },
  { id: 4, name: "Rinav Vaish", email: "rinav@example.com", role: "Developer", projects: 2, status: "Active" },
  { id: 5, name: "Rohan Das", email: "rohan@example.com", role: "Developer", projects: 1, status: "Inactive" },
];

const activeSandboxes = [
  { id: "sbx-89f1a2", project: "fastapi-gateway", cpu: "0.42 / 2.0 vCPU", memory: "312 / 2048 MB", uptime: "4m 12s", state: "RUNNING" },
  { id: "sbx-41c9b0", project: "nextjs-commerce", cpu: "1.15 / 2.0 vCPU", memory: "840 / 2048 MB", uptime: "1m 08s", state: "TESTING" },
  { id: "app-archnet-backend", project: "archnet-core", cpu: "0.12 / 2.0 vCPU", memory: "102 / 2048 MB", uptime: "7h 12m", state: "RUNNING" },
  { id: "app-archnet-frontend", project: "archnet-web", cpu: "0.05 / 2.0 vCPU", memory: "60 / 2048 MB", uptime: "6h 45m", state: "RUNNING" },
];

const llmUsage = [
  { model: "gemini-2.5-pro", calls: 42, promptTokens: "118,400", completionTokens: "24,910", cost: "$0.48" },
  { model: "llama-3.3-70b-versatile (Groq)", calls: 19, promptTokens: "54,200", completionTokens: "11,300", cost: "$0.06" },
];

export default function AdminDashboardPage() {
  const [activeTab, setActiveTab] = useState<"Observability" | "Sandboxes" | "Users" | "LLM">("Observability");
  const [search, setSearch] = useState("");
  const [userStatuses, setUserStatuses] = useState<Record<number, string>>({});

  const filteredUsers = users.filter((u) =>
    `${u.name} ${u.email}`.toLowerCase().includes(search.toLowerCase())
  );

  function toggleUserStatus(user: UserRecord) {
    setUserStatuses((prev) => ({
      ...prev,
      [user.id]: (prev[user.id] ?? user.status) === "Active" ? "Inactive" : "Active",
    }));
  }

  return (
    <main className="min-h-screen bg-[#09090b] text-zinc-100">
      <Navbar />

      <div className="mx-auto max-w-[1440px] px-4 py-6 sm:px-6">
        {/* Header */}
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-zinc-800 pb-5">
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-zinc-100 flex items-center gap-2">
              <Activity className="h-5 w-5 text-cyan-400" />
              Platform Administration & Telemetry
            </h1>
            <p className="mt-1 text-xs text-zinc-400">
              Real-time infrastructure health, multi-component Docker metrics, ephemeral sandboxes, and RBAC user directory.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Link
              href="/metrics"
              className="inline-flex h-8 items-center gap-1.5 rounded-md border border-cyan-500/40 bg-cyan-500/10 px-3 text-xs font-medium text-cyan-300 hover:bg-cyan-500/20"
            >
              <Activity className="h-3.5 w-3.5" />
              <span>Full Telemetry</span>
            </Link>
            <Link
              href="/projects"
              className="inline-flex h-8 items-center rounded-md border border-zinc-800 bg-[#121215] px-3 text-xs text-zinc-300 hover:border-zinc-700 hover:text-white"
            >
              ← Back to Projects
            </Link>
          </div>
        </div>

        {/* Sub-Tabs */}
        <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-b border-zinc-800 pb-3">
          <div className="flex items-center gap-1 rounded-md border border-zinc-800 bg-[#121215] p-0.5">
            {(["Observability", "Sandboxes", "Users", "LLM"] as const).map((tab) => (
              <button
                key={tab}
                type="button"
                onClick={() => setActiveTab(tab)}
                className={`rounded px-3 py-1 text-xs font-medium transition-colors ${
                  activeTab === tab
                    ? "bg-zinc-800 text-zinc-100 shadow-sm"
                    : "text-zinc-400 hover:text-zinc-200"
                }`}
              >
                {tab === "Observability"
                  ? "Live Infrastructure & Observability"
                  : tab === "Sandboxes"
                  ? "Active Sandboxes (4)"
                  : tab === "Users"
                  ? "RBAC Users (5)"
                  : "LLM Token Telemetry"}
              </button>
            ))}
          </div>

          {activeTab === "Users" && (
            <div className="relative w-64">
              <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-zinc-500" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Filter users..."
                className="h-7 w-full rounded-md border border-zinc-800 bg-[#121215] pl-8 pr-2.5 text-xs text-zinc-100 placeholder-zinc-500 focus:outline-none"
              />
            </div>
          )}
        </div>

        {/* Tab Body */}
        <div className="mt-4">
          {activeTab === "Observability" && (
            <div className="pt-1">
              <ServerObservabilityDashboard />
            </div>
          )}

          {activeTab === "Sandboxes" && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-zinc-300">
                  Active Sandbox & Container Instances
                </span>
                <Link
                  href="/metrics"
                  className="text-xs text-cyan-400 hover:underline font-mono"
                >
                  View live resource curves →
                </Link>
              </div>
              <div className="overflow-x-auto rounded-lg border border-zinc-800 bg-[#121215]">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-zinc-800 bg-[#0c0c0e] text-[11px] uppercase text-zinc-400 font-mono">
                      <th className="px-4 py-2.5">Container ID</th>
                      <th className="px-4 py-2.5">Target Project</th>
                      <th className="px-4 py-2.5">CPU Quota</th>
                      <th className="px-4 py-2.5">Memory Usage</th>
                      <th className="px-4 py-2.5">Uptime</th>
                      <th className="px-4 py-2.5">State</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-zinc-800/80 font-mono">
                    {activeSandboxes.map((sbx) => (
                      <tr key={sbx.id} className="hover:bg-[#18181b] transition-colors">
                        <td className="px-4 py-3 text-cyan-400 font-semibold">{sbx.id}</td>
                        <td className="px-4 py-3 text-zinc-300">{sbx.project}</td>
                        <td className="px-4 py-3 text-zinc-400">{sbx.cpu}</td>
                        <td className="px-4 py-3 text-zinc-400">{sbx.memory}</td>
                        <td className="px-4 py-3 text-zinc-400">{sbx.uptime}</td>
                        <td className="px-4 py-3">
                          <StatusBadge state={sbx.state} size="sm" />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {activeTab === "Users" && (
            <div className="overflow-x-auto rounded-lg border border-zinc-800 bg-[#121215]">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-zinc-800 bg-[#0c0c0e] text-[11px] uppercase text-zinc-400 font-mono">
                    <th className="px-4 py-2.5">User</th>
                    <th className="px-4 py-2.5">Role</th>
                    <th className="px-4 py-2.5">Projects</th>
                    <th className="px-4 py-2.5">Status</th>
                    <th className="px-4 py-2.5 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800/80">
                  {filteredUsers.map((user) => {
                    const status = userStatuses[user.id] ?? user.status;
                    return (
                      <tr key={user.id} className="hover:bg-[#18181b] transition-colors">
                        <td className="px-4 py-2.5">
                          <div className="font-semibold text-zinc-100">{user.name}</div>
                          <div className="font-mono text-[11px] text-zinc-500">{user.email}</div>
                        </td>
                        <td className="px-4 py-2.5 font-mono text-zinc-300">{user.role}</td>
                        <td className="px-4 py-2.5 font-mono text-zinc-300">{user.projects}</td>
                        <td className="px-4 py-2.5">
                          <span
                            className={`rounded-full border px-2 py-0.5 font-mono text-[10px] ${
                              status === "Active"
                                ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-400"
                                : "border-zinc-700 bg-zinc-800 text-zinc-400"
                            }`}
                          >
                            {status}
                          </span>
                        </td>
                        <td className="px-4 py-2.5 text-right">
                          <button
                            type="button"
                            onClick={() => toggleUserStatus(user)}
                            className="rounded border border-zinc-800 bg-zinc-900 px-2.5 py-1 text-xs text-zinc-300 hover:border-zinc-700 hover:text-white"
                          >
                            {status === "Active" ? "Deactivate" : "Activate"}
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}

          {activeTab === "LLM" && (
            <div className="overflow-x-auto rounded-lg border border-zinc-800 bg-[#121215]">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-zinc-800 bg-[#0c0c0e] text-[11px] uppercase text-zinc-400 font-mono">
                    <th className="px-4 py-2.5">Model Provider</th>
                    <th className="px-4 py-2.5">Remediation Invocations</th>
                    <th className="px-4 py-2.5">Prompt Tokens</th>
                    <th className="px-4 py-2.5">Completion Tokens</th>
                    <th className="px-4 py-2.5">Est. Cost</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800/80 font-mono">
                  {llmUsage.map((row) => (
                    <tr key={row.model} className="hover:bg-[#18181b] transition-colors">
                      <td className="px-4 py-3 text-zinc-100 font-semibold">{row.model}</td>
                      <td className="px-4 py-3 text-zinc-300">{row.calls}</td>
                      <td className="px-4 py-3 text-zinc-400">{row.promptTokens}</td>
                      <td className="px-4 py-3 text-zinc-400">{row.completionTokens}</td>
                      <td className="px-4 py-3 text-emerald-400 font-semibold">{row.cost}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </main>
  );
}
