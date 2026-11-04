"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  FolderGit2,
  Plus,
  ArrowUpRight,
  ArrowRight,
  ShieldCheck,
  Clock,
  AlertTriangle,
  Sparkles,
} from "lucide-react";
import Navbar from "@/components/layout/Navbar";
import { Project } from "@/lib/api/types";
import { projectsApi } from "@/lib/api/projectsApi";

type ProjectStatus = "Deployed" | "Processing" | "Failed" | "Pending";

const defaultProjects: Project[] = [
  {
    id: "1",
    name: "My Portfolio",
    description: "Personal portfolio application with static site generator and modern CSS.",
    status: "Deployed",
    updated: "2 hours ago",
    repo: "github.com/example/frontend",
  },
  {
    id: "2",
    name: "E-Commerce App",
    description: "Full-stack shopping application with FastAPI backend and PostgreSQL database.",
    status: "Processing",
    updated: "5 hours ago",
    repo: "github.com/example/ecommerce",
  },
  {
    id: "3",
    name: "Chat Application",
    description: "Real-time messaging application with WebSocket server and Redis event bus.",
    status: "Failed",
    updated: "Yesterday",
    repo: "github.com/example/chat-app",
  },
];

const statusStyles: Record<string, { bg: string; text: string; border: string; dot: string }> = {
  Deployed: {
    bg: "bg-emerald-500/10",
    text: "text-emerald-400",
    border: "border-emerald-500/30",
    dot: "bg-emerald-400 shadow-[0_0_8px_#34d399]",
  },
  Processing: {
    bg: "bg-amber-500/10",
    text: "text-amber-400",
    border: "border-amber-500/30",
    dot: "bg-amber-400 shadow-[0_0_8px_#fbbf24]",
  },
  Pending: {
    bg: "bg-amber-500/10",
    text: "text-amber-400",
    border: "border-amber-500/30",
    dot: "bg-amber-400 shadow-[0_0_8px_#fbbf24]",
  },
  Failed: {
    bg: "bg-rose-500/10",
    text: "text-rose-400",
    border: "border-rose-500/30",
    dot: "bg-rose-400 shadow-[0_0_8px_#f87171]",
  },
};

function SemiCircleGauge({
  value,
  label,
  detail,
}: {
  value: number;
  label: string;
  detail: string;
}) {
  const progress = Math.max(0, Math.min(100, value));

  return (
    <div className="flex flex-col items-center justify-center">
      <div className="relative w-full max-w-[280px]">
        <svg
          viewBox="0 0 200 120"
          className="w-full overflow-visible"
          role="img"
          aria-label={`${label}: ${progress}%`}
        >
          <defs>
            <linearGradient id="dashboardGauge" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#06b6d4" />
              <stop offset="60%" stopColor="#3b82f6" />
              <stop offset="100%" stopColor="#818cf8" />
            </linearGradient>
            <filter id="dashboardGlow">
              <feGaussianBlur stdDeviation="3.5" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* Background track */}
          <path
            d="M 18 100 A 82 82 0 0 1 182 100"
            fill="none"
            stroke="#181a20"
            strokeWidth="12"
            strokeLinecap="round"
          />

          {/* Active Progress fill */}
          <path
            d="M 18 100 A 82 82 0 0 1 182 100"
            fill="none"
            stroke="url(#dashboardGauge)"
            strokeWidth="12"
            strokeLinecap="round"
            pathLength="100"
            strokeDasharray="100"
            strokeDashoffset={100 - progress}
            filter="url(#dashboardGlow)"
            className="transition-all duration-1000 ease-out"
          />
        </svg>

        <div className="absolute inset-x-0 bottom-0 flex flex-col items-center">
          <span className="font-heading text-4xl font-extrabold tracking-tight text-white">
            {progress}%
          </span>
          <span className="mt-1 font-mono text-[10px] uppercase tracking-widest text-cyan-400">
            {label}
          </span>
        </div>
      </div>

      <p className="mt-4 text-center font-mono text-xs text-zinc-400">
        {detail}
      </p>
    </div>
  );
}

function StatCard({
  label,
  value,
  description,
  accent,
  icon,
}: {
  label: string;
  value: number | string;
  description: string;
  accent: string;
  icon: React.ReactNode;
}) {
  return (
    <div className="group relative overflow-hidden rounded-2xl border border-zinc-800/80 bg-[#0c0e12]/90 p-5 transition-all duration-300 hover:-translate-y-0.5 hover:border-zinc-700 sm:p-6">
      <div className="relative flex items-center justify-between">
        <span className="font-mono text-xs uppercase tracking-wider text-zinc-400">
          {label}
        </span>
        <span className="text-zinc-500 group-hover:text-zinc-300 transition-colors">
          {icon}
        </span>
      </div>

      <div className={`relative mt-4 font-heading text-3xl font-extrabold tracking-tight ${accent}`}>
        {value}
      </div>

      <p className="relative mt-2 text-xs text-zinc-500">
        {description}
      </p>
    </div>
  );
}

function ProjectCard({ project }: { project: Project }) {
  const style = statusStyles[project.status] || statusStyles.Processing;

  return (
    <div className="group relative flex min-h-[220px] flex-col justify-between overflow-hidden rounded-2xl border border-zinc-800/80 bg-[#0c0e12]/90 p-6 transition-all duration-300 hover:-translate-y-0.5 hover:border-zinc-700 hover:bg-[#101319]">
      <div>
        <div className="flex items-center justify-between gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-zinc-800 bg-zinc-900/80 text-cyan-400 font-mono text-sm">
            ◈
          </div>

          <span className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 font-mono text-[11px] font-medium ${style.border} ${style.bg} ${style.text}`}>
            <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} />
            {project.status}
          </span>
        </div>

        <h3 className="mt-5 font-heading text-lg font-bold tracking-tight text-white group-hover:text-cyan-300 transition-colors">
          {project.name}
        </h3>

        <p className="mt-1.5 text-xs leading-relaxed text-zinc-400 line-clamp-2">
          {project.description}
        </p>
      </div>

      <div className="mt-6 flex items-center justify-between border-t border-zinc-800/60 pt-4 font-mono text-xs">
        <span className="text-zinc-500">Updated {project.updated}</span>
        <Link
          href={`/projects/${project.id}`}
          className="inline-flex items-center gap-1 text-zinc-300 transition-colors group-hover:text-cyan-400"
        >
          <span>Open project</span>
          <ArrowUpRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
        </Link>
      </div>
    </div>
  );
}

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>(defaultProjects);
  const [searchTerm, setSearchTerm] = useState("");
  const [selectedStatus, setSelectedStatus] = useState<string>("All");

  useEffect(() => {
    async function loadProjects() {
      try {
        const list = await projectsApi.list();
        if (list && list.length > 0) {
          setProjects(list);
        }
      } catch {
        // Fallback to default demo projects
      }
    }
    loadProjects();
  }, []);

  const stats = useMemo(() => {
    const total = projects.length;
    const deployed = projects.filter((p) => p.status === "Deployed").length;
    const processing = projects.filter((p) => p.status === "Processing" || p.status === "Pending").length;
    const failed = projects.filter((p) => p.status === "Failed").length;
    const rate = total > 0 ? Math.round((deployed / total) * 100) : 0;

    return { total, deployed, processing, failed, rate };
  }, [projects]);

  const filteredProjects = useMemo(() => {
    return projects.filter((p) => {
      const matchesSearch =
        p.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
        p.description.toLowerCase().includes(searchTerm.toLowerCase());
      const matchesStatus =
        selectedStatus === "All" || p.status === selectedStatus;
      return matchesSearch && matchesStatus;
    });
  }, [projects, searchTerm, selectedStatus]);

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#08090d] text-zinc-100 selection:bg-cyan-500/20 selection:text-cyan-200">
      {/* Ambient glows */}
      <div className="pointer-events-none absolute -left-40 top-32 h-[500px] w-[500px] rounded-full bg-cyan-500/[0.06] blur-[150px]" />
      <div className="pointer-events-none absolute right-0 top-1/3 h-[500px] w-[500px] rounded-full bg-indigo-500/[0.06] blur-[150px]" />

      <div className="relative z-10 mx-auto max-w-[1380px] px-5 pb-20 sm:px-8 lg:px-12">
        <Navbar />

        {/* 1. Header Section */}
        <section className="flex flex-col justify-between gap-6 pb-10 pt-12 sm:pt-16 lg:flex-row lg:items-end">
          <div className="max-w-2xl">
            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-1.5 font-mono text-xs uppercase tracking-wider text-emerald-300">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 shadow-[0_0_8px_#34d399]" />
              Your Control Centre
            </div>

            <h1 className="font-heading text-3xl font-extrabold tracking-tight text-white sm:text-4xl lg:text-5xl">
              YOUR DASHBOARD <br />
              <span className="text-cyan-400">AT A GLANCE.</span>
            </h1>

            <p className="mt-4 text-sm leading-relaxed text-zinc-400 sm:text-base">
              Your projects, deployments and development activity. Everything you need to keep building, in one place.
            </p>
          </div>

          <div>
            <Link
              href="/projects/new"
              className="inline-flex items-center gap-2 rounded-xl bg-white px-5 py-3.5 text-sm font-semibold text-black transition-all hover:bg-zinc-200 active:scale-[0.99] shadow-sm"
            >
              <Plus className="h-4 w-4" />
              <span>New project</span>
              <ArrowUpRight className="h-4 w-4" />
            </Link>
          </div>
        </section>

        {/* 2. Stat Cards Grid (4 Columns) */}
        <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            label="Total projects"
            value={stats.total}
            description="Projects in your workspace"
            accent="text-white"
            icon={<FolderGit2 className="h-4 w-4" />}
          />
          <StatCard
            label="Deployed"
            value={stats.deployed}
            description="Successfully deployed projects"
            accent="text-emerald-400"
            icon={<ShieldCheck className="h-4 w-4 text-emerald-400" />}
          />
          <StatCard
            label="In progress"
            value={stats.processing}
            description="Projects being processed"
            accent="text-amber-400"
            icon={<Clock className="h-4 w-4 text-amber-400" />}
          />
          <StatCard
            label="Failed"
            value={stats.failed}
            description="Projects needing attention"
            accent="text-rose-400"
            icon={<AlertTriangle className="h-4 w-4 text-rose-400" />}
          />
        </section>

        {/* 3. Middle Section: Deployment Overview & What's Next */}
        <section className="mt-8 grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* Left: Deployment Analytics with Gauge */}
          <div className="rounded-2xl border border-zinc-800/80 bg-[#0c0e12]/90 p-6 lg:col-span-7 flex flex-col justify-between">
            <div>
              <p className="font-mono text-xs uppercase tracking-wider text-cyan-400">
                Deployment Analytics
              </p>
              <h2 className="mt-1 font-heading text-xl font-bold tracking-tight text-white">
                Deployment overview
              </h2>
            </div>

            <div className="my-8 grid grid-cols-1 items-center gap-8 md:grid-cols-2">
              <SemiCircleGauge
                value={stats.rate}
                label="Deployed"
                detail={`${stats.deployed} out of ${stats.total} projects deployed`}
              />

              <div className="space-y-4">
                {/* Deployed */}
                <div>
                  <div className="flex items-center justify-between text-xs font-mono">
                    <span className="inline-flex items-center gap-2 text-zinc-300">
                      <span className="h-2 w-2 rounded-full bg-emerald-400" />
                      Successfully deployed
                    </span>
                    <span className="font-bold text-white">{stats.deployed}</span>
                  </div>
                  <div className="mt-2 h-1.5 w-full rounded-full bg-zinc-800">
                    <div
                      className="h-full rounded-full bg-emerald-400 transition-all duration-700"
                      style={{ width: `${stats.total > 0 ? (stats.deployed / stats.total) * 100 : 0}%` }}
                    />
                  </div>
                </div>

                {/* Processing */}
                <div>
                  <div className="flex items-center justify-between text-xs font-mono">
                    <span className="inline-flex items-center gap-2 text-zinc-300">
                      <span className="h-2 w-2 rounded-full bg-amber-400" />
                      Currently processing
                    </span>
                    <span className="font-bold text-white">{stats.processing}</span>
                  </div>
                  <div className="mt-2 h-1.5 w-full rounded-full bg-zinc-800">
                    <div
                      className="h-full rounded-full bg-amber-400 transition-all duration-700"
                      style={{ width: `${stats.total > 0 ? (stats.processing / stats.total) * 100 : 0}%` }}
                    />
                  </div>
                </div>

                {/* Failed */}
                <div>
                  <div className="flex items-center justify-between text-xs font-mono">
                    <span className="inline-flex items-center gap-2 text-zinc-300">
                      <span className="h-2 w-2 rounded-full bg-rose-400" />
                      Needs attention
                    </span>
                    <span className="font-bold text-white">{stats.failed}</span>
                  </div>
                  <div className="mt-2 h-1.5 w-full rounded-full bg-zinc-800">
                    <div
                      className="h-full rounded-full bg-rose-400 transition-all duration-700"
                      style={{ width: `${stats.total > 0 ? (stats.failed / stats.total) * 100 : 0}%` }}
                    />
                  </div>
                </div>
              </div>
            </div>

            <p className="border-t border-zinc-800/60 pt-4 text-xs text-zinc-500">
              Deployment rate represents the percentage of projects currently marked as deployed.
            </p>
          </div>

          {/* Right: Quick Access & Actions */}
          <div className="rounded-2xl border border-zinc-800/80 bg-[#0c0e12]/90 p-6 lg:col-span-5 flex flex-col justify-between">
            <div>
              <p className="font-mono text-xs uppercase tracking-wider text-cyan-400">
                Quick Access
              </p>
              <h2 className="mt-1 font-heading text-xl font-bold tracking-tight text-white">
                What&apos;s next?
              </h2>
              <p className="mt-1 text-xs text-zinc-400">
                Jump straight into your next development task.
              </p>
            </div>

            <div className="my-6 space-y-3.5">
              <Link
                href="/projects/new"
                className="group flex items-center justify-between rounded-xl border border-zinc-800 bg-[#0e1014] p-4 transition-all hover:border-zinc-700 hover:bg-[#14161d]"
              >
                <div className="flex items-center gap-3.5">
                  <span className="flex h-10 w-10 items-center justify-center rounded-lg border border-zinc-700 bg-zinc-800 text-cyan-400">
                    <Plus className="h-4 w-4" />
                  </span>
                  <div>
                    <h3 className="text-sm font-semibold text-white group-hover:text-cyan-300 transition-colors">
                      Create a project
                    </h3>
                    <p className="text-xs text-zinc-500">
                      Start with a new repository
                    </p>
                  </div>
                </div>
                <ArrowRight className="h-4 w-4 text-zinc-500 transition-transform group-hover:translate-x-1 group-hover:text-cyan-400" />
              </Link>

              <Link
                href="/features"
                className="group flex items-center justify-between rounded-xl border border-zinc-800 bg-[#0e1014] p-4 transition-all hover:border-zinc-700 hover:bg-[#14161d]"
              >
                <div className="flex items-center gap-3.5">
                  <span className="flex h-10 w-10 items-center justify-center rounded-lg border border-zinc-700 bg-zinc-800 text-indigo-400">
                    <Sparkles className="h-4 w-4" />
                  </span>
                  <div>
                    <h3 className="text-sm font-semibold text-white group-hover:text-indigo-300 transition-colors">
                      Explore AgentCloud
                    </h3>
                    <p className="text-xs text-zinc-500">
                      Learn about the platform & specs
                    </p>
                  </div>
                </div>
                <ArrowRight className="h-4 w-4 text-zinc-500 transition-transform group-hover:translate-x-1 group-hover:text-indigo-400" />
              </Link>
            </div>

            <div className="rounded-xl border border-cyan-500/20 bg-cyan-500/[0.05] p-3 text-center">
              <p className="font-mono text-[11px] text-cyan-300">
                16-state optimistic concurrency engine active
              </p>
            </div>
          </div>
        </section>

        {/* 4. Bottom Section: Recent Projects Grid */}
        <section className="mt-12 space-y-6">
          <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
            <div>
              <p className="font-mono text-xs uppercase tracking-wider text-cyan-400">
                Your Workspace
              </p>
              <h2 className="mt-1 font-heading text-2xl font-bold tracking-tight text-white">
                Recent projects.
              </h2>
              <p className="mt-1 text-xs text-zinc-400">
                Pick up where you left off.
              </p>
            </div>

            <div className="flex items-center gap-3">
              {/* Filter Pills */}
              <div className="flex items-center gap-1.5 rounded-xl border border-zinc-800 bg-[#0c0e12] p-1 font-mono text-xs">
                {["All", "Deployed", "Processing", "Failed"].map((status) => (
                  <button
                    key={status}
                    onClick={() => setSelectedStatus(status)}
                    className={`rounded-lg px-3 py-1.5 transition-colors ${
                      selectedStatus === status
                        ? "bg-zinc-800 font-bold text-white"
                        : "text-zinc-400 hover:text-zinc-200"
                    }`}
                  >
                    {status}
                  </button>
                ))}
              </div>

              <span className="rounded-full border border-zinc-800 bg-[#0c0e12] px-3.5 py-1.5 font-mono text-xs text-zinc-400">
                {filteredProjects.length} projects
              </span>
            </div>
          </div>

          {/* Project Cards Grid */}
          <div className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
            {filteredProjects.map((project) => (
              <ProjectCard key={project.id} project={project} />
            ))}
          </div>

          {filteredProjects.length === 0 && (
            <div className="rounded-2xl border border-zinc-800/80 bg-[#0c0e12]/60 py-16 text-center">
              <p className="font-mono text-sm text-zinc-400">No projects found matching the criteria.</p>
            </div>
          )}
        </section>

        {/* 5. Bottom Workflow Banner */}
        <section className="mt-14 overflow-hidden rounded-2xl border border-zinc-800/80 bg-gradient-to-r from-[#0c0e14] via-[#10131d] to-[#0c0e14] p-8 sm:p-10">
          <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
            <div>
              <p className="font-mono text-xs uppercase tracking-widest text-cyan-400">
                The AgentCloud Workflow
              </p>
              <h2 className="mt-2 font-heading text-2xl font-bold tracking-tight text-white sm:text-3xl">
                Build. Analyze. Deploy.
              </h2>
              <p className="mt-2 max-w-xl text-xs sm:text-sm text-zinc-400 leading-relaxed">
                Bring your repositories into one workspace and take your projects from code to verified production deployment.
              </p>
            </div>

            <div>
              <Link
                href="/projects/new"
                className="inline-flex items-center gap-2 rounded-xl bg-white px-6 py-3.5 text-sm font-semibold text-black transition-all hover:bg-zinc-200 active:scale-[0.99] shadow-sm"
              >
                <span>Get started</span>
                <ArrowUpRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </section>

        {/* Minimal Footer */}
        <footer className="mt-14 flex flex-col items-center justify-between gap-4 border-t border-zinc-800/60 pt-8 sm:flex-row font-mono text-xs text-zinc-500">
          <div className="flex items-center gap-2">
            <span className="font-heading font-bold text-zinc-300">AgentCloud</span>
          </div>
          <div>
            Build. Analyze. Deploy. All in one place.
          </div>
        </footer>
      </div>
    </main>
  );
}
