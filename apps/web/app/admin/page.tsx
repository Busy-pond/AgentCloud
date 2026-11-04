
"use client";

import { useState } from "react";
import Link from "next/link";
import Navbar from "@/components/layout/Navbar";

type User = {
  id: number;
  name: string;
  email: string;
  role: "Admin" | "Developer";
  projects: number;
  status: "Active" | "Inactive";
};

const users: User[] = [
  { id: 1, name: "Srishti Sinha", email: "srishti@example.com", role: "Admin", projects: 5, status: "Active" },
  { id: 2, name: "Anushka Gahlowt", email: "anushka@example.com", role: "Developer", projects: 3, status: "Active" },
  { id: 3, name: "Shaivi Pandey", email: "shaivi@example.com", role: "Developer", projects: 4, status: "Active" },
  { id: 4, name: "Rinav Vaish", email: "rinav@example.com", role: "Developer", projects: 2, status: "Active" },
  { id: 5, name: "Rohan Das", email: "rohan@example.com", role: "Developer", projects: 1, status: "Inactive" },
];

const activities = [
  { title: "New project created", detail: "AgentCloud Web Application", time: "2 minutes ago", type: "project" },
  { title: "Deployment completed", detail: "Frontend production build", time: "18 minutes ago", type: "deployment" },
  { title: "Repository connected", detail: "GitHub repository linked", time: "42 minutes ago", type: "repository" },
  { title: "New user registered", detail: "Developer account created", time: "1 hour ago", type: "user" },
  { title: "Code analysis completed", detail: "Repository inspection finished", time: "3 hours ago", type: "analysis" },
];

const projects = [
  { name: "AgentCloud", owner: "Srishti Sinha", status: "Deployed", updated: "Today" },
  { name: "SnapLink", owner: "Anushka Gahlowt", status: "Processing", updated: "Today" },
  { name: "CertiScan", owner: "Shaivi Pandey", status: "Failed", updated: "Yesterday" },
  { name: "Code Review Agent", owner: "Rinav Vaish", status: "Deployed", updated: "Yesterday" },
];

const projectStatusStyles: Record<string, string> = {
  Deployed: "border-emerald-400/20 bg-emerald-400/10 text-emerald-300",
  Processing: "border-amber-400/20 bg-amber-400/10 text-amber-300",
  Failed: "border-rose-400/20 bg-rose-400/10 text-rose-300",
};

function Label({ children }: { children: React.ReactNode }) {
  return (
    <p className="font-mono text-[10px] tracking-[0.22em] text-[#899bff]">
      {children}
    </p>
  );
}

function MetricCard({
  title,
  value,
  change,
  symbol,
}: {
  title: string;
  value: string;
  change: string;
  symbol: string;
}) {
  return (
    <div className="rounded-2xl border border-white/[0.09] bg-[#0e1014] p-5 transition hover:border-[#899bff]/25">
      <div className="flex items-center justify-between">
        <p className="font-serif text-sm text-[#929aaa]">{title}</p>
        <span className="flex h-9 w-9 items-center justify-center rounded-xl border border-[#899bff]/20 bg-[#899bff]/[0.08] text-sm text-[#a5b4fc]">
          {symbol}
        </span>
      </div>
      <p className="mt-5 text-3xl font-semibold text-white">{value}</p>
      <p className="mt-2 font-serif text-xs text-[#737d90]">{change}</p>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  return (
    <span className={`rounded-full border px-3 py-1.5 font-serif text-[10px] ${projectStatusStyles[status] ?? "border-white/10 text-[#929aaa]"}`}>
      {status}
    </span>
  );
}

export default function AdminDashboardPage() {
  const [activeTab, setActiveTab] = useState<"Users" | "Projects">("Users");
  const [search, setSearch] = useState("");
  const [userStatuses, setUserStatuses] = useState<Record<number, string>>({});
  const [selectedUser, setSelectedUser] = useState<User | null>(null);

  const filteredUsers = users.filter((user) =>
    `${user.name} ${user.email}`.toLowerCase().includes(search.toLowerCase())
  );

  const filteredProjects = projects.filter((project) =>
    `${project.name} ${project.owner}`.toLowerCase().includes(search.toLowerCase())
  );

  function toggleUserStatus(user: User) {
    setUserStatuses((previous) => ({
      ...previous,
      [user.id]:
        (previous[user.id] ?? user.status) === "Active"
          ? "Inactive"
          : "Active",
    }));
  }

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#080a0d] text-white">
      <div className="pointer-events-none absolute -left-40 top-40 h-[450px] w-[450px] rounded-full bg-[#102b38]/20 blur-[140px]" />
      <div className="pointer-events-none absolute -right-20 top-[35%] h-[400px] w-[400px] rounded-full bg-[#26346c]/15 blur-[140px]" />

      <div className="relative z-10 mx-auto max-w-[1440px] px-6 pb-20 sm:px-10 lg:px-16">
        <Navbar />

        <div className="mt-7 flex items-center justify-between">
          <Link href="/projects" className="font-serif text-sm text-[#c3c9d8] transition hover:text-white">
            ← Back to workspace
          </Link>
          <span className="rounded-full border border-[#899bff]/20 bg-[#899bff]/[0.06] px-4 py-2 font-serif text-xs text-[#a5b4fc]">
            ADMIN CONSOLE
          </span>
        </div>

        {/* Header */}
        <section className="pb-10 pt-16 sm:pt-20">
          <Label>PLATFORM MANAGEMENT</Label>
          <h1
            className="mt-5 text-2xl font-bold uppercase leading-[1.8] sm:text-3xl"
            style={{ fontFamily: "'Press Start 2P', monospace" }}
          >
            ADMIN PANEL<span className="text-[#a5b4fc]">.</span>
          </h1>
          <p className="mt-6 max-w-2xl font-serif text-base leading-8 text-[#a0a7b5]">
            Monitor platform activity, manage users, track projects, and
            oversee deployment operations from one central workspace.
          </p>
        </section>

        {/* Preview notice */}
        <div className="mb-8 rounded-2xl border border-amber-400/20 bg-amber-400/[0.05] p-5">
          <p className="font-serif text-sm text-amber-200">
            ● Admin dashboard preview
          </p>
          <p className="mt-2 font-serif text-xs leading-6 text-[#929aaa]">
            The data on this page is illustrative demo data. User management,
            platform metrics, and system monitoring require backend
            integration and administrator authentication.
          </p>
        </div>

        {/* Metrics */}
        <section className="mb-12">
          <div className="mb-5">
            <Label>PLATFORM OVERVIEW</Label>
            <h2 className="mt-3 font-serif text-2xl font-semibold">
              At a glance
            </h2>
          </div>

          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <MetricCard title="Total users" value="128" change="Demo platform data" symbol="♙" />
            <MetricCard title="Total projects" value="246" change="Demo platform data" symbol="▧" />
            <MetricCard title="Deployments" value="184" change="Demo platform data" symbol="↗" />
            <MetricCard title="Failed builds" value="12" change="Demo platform data" symbol="!" />
          </div>
        </section>

        {/* System health */}
        <section className="mb-12">
          <div className="mb-5">
            <Label>INFRASTRUCTURE</Label>
            <h2 className="mt-3 font-serif text-2xl font-semibold">
              System health
            </h2>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { name: "API service", status: "Demo status: operational" },
              { name: "Database", status: "Demo status: operational" },
              { name: "Redis cache", status: "Demo status: operational" },
              { name: "Deployment engine", status: "Not connected" },
            ].map((service) => (
              <div key={service.name} className="rounded-2xl border border-white/[0.09] bg-[#0e1014] p-5">
                <div className="flex items-center justify-between gap-2">
                  <p className="font-serif text-sm text-white">{service.name}</p>
                  <span className={`h-2 w-2 rounded-full ${service.status === "Not connected" ? "bg-amber-300" : "bg-emerald-300"}`} />
                </div>
                <p className="mt-4 font-serif text-xs text-[#929aaa]">{service.status}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Management */}
        <section className="mb-12">
          <div className="mb-6">
            <Label>MANAGEMENT CONSOLE</Label>
            <h2 className="mt-3 font-serif text-2xl font-semibold">
              Manage platform resources
            </h2>
          </div>

          <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
            <div className="flex gap-2">
              {(["Users", "Projects"] as const).map((tab) => (
                <button
                  key={tab}
                  onClick={() => {
                    setActiveTab(tab);
                    setSearch("");
                    setSelectedUser(null);
                  }}
                  className={`rounded-full border px-5 py-2.5 font-serif text-xs transition ${
                    activeTab === tab
                      ? "border-[#a5b4fc]/30 bg-[#899bff]/10 text-[#c7ceff]"
                      : "border-white/10 text-[#8992a2] hover:text-white"
                  }`}
                >
                  {tab}
                </button>
              ))}
            </div>

            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder={`Search ${activeTab.toLowerCase()}...`}
              className="w-full rounded-full border border-white/10 bg-[#0e1014] px-5 py-3 font-serif text-xs text-white outline-none placeholder:text-[#626c7e] focus:border-[#899bff]/50 sm:max-w-xs"
            />
          </div>

          <div className="mt-5 overflow-x-auto rounded-[22px] border border-white/[0.09] bg-[#0e1014]">
            {activeTab === "Users" ? (
              <table className="w-full min-w-[750px] text-left">
                <thead>
                  <tr className="border-b border-white/[0.08]">
                    {["User", "Role", "Projects", "Status", "Action"].map((heading) => (
                      <th key={heading} className="px-5 py-5 font-mono text-[10px] font-normal tracking-wider text-[#737d90]">
                        {heading}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {filteredUsers.map((user) => {
                    const status = userStatuses[user.id] ?? user.status;
                    return (
                      <tr key={user.id} className="border-b border-white/[0.06] last:border-0">
                        <td className="px-5 py-5">
                          <p className="font-serif text-sm text-white">{user.name}</p>
                          <p className="mt-1 font-serif text-xs text-[#737d90]">{user.email}</p>
                        </td>
                        <td className="px-5 py-5 font-serif text-xs text-[#c3c9d8]">{user.role}</td>
                        <td className="px-5 py-5 font-serif text-xs text-[#c3c9d8]">{user.projects}</td>
                        <td className="px-5 py-5">
                          <span className={`rounded-full border px-3 py-1.5 font-serif text-[10px] ${status === "Active" ? "border-emerald-400/20 bg-emerald-400/10 text-emerald-300" : "border-white/10 text-[#929aaa]"}`}>
                            {status}
                          </span>
                        </td>
                        <td className="px-5 py-5">
                          <button
                            onClick={() => setSelectedUser(user)}
                            className="mr-3 font-serif text-xs text-[#a5b4fc] hover:text-white"
                          >
                            Details
                          </button>
                          <button
                            onClick={() => toggleUserStatus(user)}
                            className="font-serif text-xs text-[#929aaa] hover:text-white"
                          >
                            {status === "Active" ? "Deactivate" : "Activate"}
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            ) : (
              <table className="w-full min-w-[650px] text-left">
                <thead>
                  <tr className="border-b border-white/[0.08]">
                    {["Project", "Owner", "Last updated", "Status"].map((heading) => (
                      <th key={heading} className="px-5 py-5 font-mono text-[10px] font-normal tracking-wider text-[#737d90]">
                        {heading}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {filteredProjects.map((project) => (
                    <tr key={project.name} className="border-b border-white/[0.06] last:border-0">
                      <td className="px-5 py-5 font-serif text-sm text-white">{project.name}</td>
                      <td className="px-5 py-5 font-serif text-xs text-[#c3c9d8]">{project.owner}</td>
                      <td className="px-5 py-5 font-serif text-xs text-[#929aaa]">{project.updated}</td>
                      <td className="px-5 py-5"><StatusBadge status={project.status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}

            {((activeTab === "Users" && filteredUsers.length === 0) ||
              (activeTab === "Projects" && filteredProjects.length === 0)) && (
              <p className="p-8 text-center font-serif text-sm text-[#929aaa]">
                No matching records found.
              </p>
            )}
          </div>
        </section>

        {/* User details */}
        {selectedUser && (
          <section className="mb-12 rounded-2xl border border-[#899bff]/20 bg-[#111522] p-6">
            <div className="flex items-center justify-between gap-3">
              <Label>USER DETAILS</Label>
              <button onClick={() => setSelectedUser(null)} className="text-sm text-[#929aaa] hover:text-white">
                ✕
              </button>
            </div>
            <h3 className="mt-4 font-serif text-xl font-semibold">{selectedUser.name}</h3>
            <p className="mt-2 font-serif text-sm text-[#929aaa]">{selectedUser.email}</p>
            <div className="mt-5 grid grid-cols-2 gap-4 sm:grid-cols-3">
              <div>
                <p className="font-serif text-xs text-[#737d90]">Role</p>
                <p className="mt-2 font-serif text-sm text-white">{selectedUser.role}</p>
              </div>
              <div>
                <p className="font-serif text-xs text-[#737d90]">Projects</p>
                <p className="mt-2 font-serif text-sm text-white">{selectedUser.projects}</p>
              </div>
              <div>
                <p className="font-serif text-xs text-[#737d90]">Account status</p>
                <p className="mt-2 font-serif text-sm text-white">{userStatuses[selectedUser.id] ?? selectedUser.status}</p>
              </div>
            </div>
          </section>
        )}

        {/* Activity */}
        <section className="mb-12">
          <div className="mb-5">
            <Label>PLATFORM TIMELINE</Label>
            <h2 className="mt-3 font-serif text-2xl font-semibold">
              Recent activity
            </h2>
          </div>

          <div className="rounded-[22px] border border-white/[0.09] bg-[#0e1014] p-5 sm:p-7">
            {activities.map((activity, index) => (
              <div key={activity.title} className="flex gap-4">
                <div className="flex flex-col items-center">
                  <span className="mt-1 h-2.5 w-2.5 rounded-full bg-[#899bff]" />
                  {index !== activities.length - 1 && (
                    <span className="my-2 min-h-10 w-px bg-white/10" />
                  )}
                </div>
                <div className="flex flex-1 flex-col justify-between gap-2 pb-6 sm:flex-row sm:items-start">
                  <div>
                    <p className="font-serif text-sm text-white">{activity.title}</p>
                    <p className="mt-1 font-serif text-xs text-[#737d90]">{activity.detail}</p>
                  </div>
                  <p className="font-serif text-[10px] text-[#687182]">{activity.time}</p>
                </div>
              </div>
            ))}
          </div>
        </section>

        <footer className="mt-16 border-t border-white/[0.08] pt-6">
          <p className="font-serif text-xs text-[#687182]">
            AgentCloud — Build. Analyze. Deploy. All in one place.
          </p>
        </footer>
      </div>
    </main>
  );
}
