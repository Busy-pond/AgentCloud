"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { motion } from "motion/react";
import {
  Layers,
  Sparkles,
  ExternalLink,
  Plus,
  RefreshCw,
  Search,
  Filter,
  CheckCircle2,
  Clock,
  AlertTriangle,
  FolderGit2,
  ArrowUpRight,
} from "lucide-react";
import Navbar from "@/components/layout/Navbar";
import { projectsApi } from "@/lib/api/projectsApi";
import { Project } from "@/lib/api/types";

const statusStyles: Record<string, string> = {
  Deployed: "border-emerald-400/20 bg-emerald-400/10 text-emerald-300",
  Processing: "border-amber-400/20 bg-amber-400/10 text-amber-300",
  Failed: "border-rose-400/20 bg-rose-400/10 text-rose-300",
  Pending: "border-gray-400/20 bg-gray-400/10 text-gray-300",
};

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<"ALL" | "Deployed" | "Processing" | "Failed">("ALL");

  const fetchProjects = async () => {
    setLoading(true);
    try {
      const data = await projectsApi.list();
      setProjects(data);
    } catch (err) {
      console.error("Failed to fetch projects:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProjects();
  }, []);

  const filteredProjects = useMemo(() => {
    return projects.filter((p) => {
      if (statusFilter !== "ALL" && p.status !== statusFilter) return false;
      if (
        search &&
        !p.name.toLowerCase().includes(search.toLowerCase()) &&
        !p.description.toLowerCase().includes(search.toLowerCase()) &&
        !p.repo.toLowerCase().includes(search.toLowerCase())
      ) {
        return false;
      }
      return true;
    });
  }, [projects, statusFilter, search]);

  const stats = useMemo(() => {
    const total = projects.length;
    const deployed = projects.filter((p) => p.status === "Deployed").length;
    const processing = projects.filter((p) => p.status === "Processing").length;
    const failed = projects.filter((p) => p.status === "Failed").length;
    const rate = total > 0 ? Math.round((deployed / total) * 100) : 0;

    return { total, deployed, processing, failed, rate };
  }, [projects]);

  return (
    <main className="min-h-screen bg-[#090a0d] text-white">
      {/* Top Background Glow */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute left-1/2 top-0 h-[400px] w-[600px] -translate-x-1/2 rounded-full bg-cyan-500/[0.05] blur-[120px]" />
      </div>

      <div className="relative z-10 mx-auto max-w-[1440px] px-6 sm:px-10 lg:px-16">
        <Navbar />

        {/* Header section */}
        <section className="pb-10 pt-10">
          <div className="flex flex-wrap items-center justify-between gap-6">
            <div>
              <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 font-mono text-xs text-gray-300">
                <span className="h-1.5 w-1.5 rounded-full bg-cyan-400" />
                Workspaces & Deployments
              </div>
              <h1 className="mt-3 text-3xl font-bold tracking-tight text-white sm:text-4xl">
                Active Projects
              </h1>
              <p className="mt-2 text-sm text-gray-400">
                Inspect scanned repositories, monitor real-time AI remediation, and manage live applications.
              </p>
            </div>

            <div className="flex items-center gap-3">
              <button
                onClick={fetchProjects}
                disabled={loading}
                className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-white/[0.04] px-4 py-2.5 text-xs font-medium text-gray-300 transition-all hover:bg-white/10 hover:text-white"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin text-cyan-400" : ""}`} />
                Refresh
              </button>

              <Link
                href="/projects/new"
                className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-600 to-indigo-600 px-5 py-2.5 text-xs font-semibold text-white shadow-lg shadow-cyan-950/40 transition-all hover:brightness-110"
              >
                <Plus className="h-4 w-4" />
                New Deployment Project
              </Link>
            </div>
          </div>

          {/* Metric Stats Cards */}
          <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-2xl border border-white/[0.08] bg-[#101319] p-5">
              <div className="flex items-center justify-between text-xs text-gray-400">
                <span>Total Workspaces</span>
                <Layers className="h-4 w-4 text-cyan-400" />
              </div>
              <div className="mt-3 text-3xl font-bold text-white">{stats.total}</div>
              <p className="mt-1 text-xs text-gray-500">Connected repositories</p>
            </div>

            <div className="rounded-2xl border border-white/[0.08] bg-[#101319] p-5">
              <div className="flex items-center justify-between text-xs text-gray-400">
                <span>Active & Healthy</span>
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
              </div>
              <div className="mt-3 text-3xl font-bold text-emerald-400">{stats.deployed}</div>
              <p className="mt-1 text-xs text-gray-500">Live on Traefik ingress</p>
            </div>

            <div className="rounded-2xl border border-white/[0.08] bg-[#101319] p-5">
              <div className="flex items-center justify-between text-xs text-gray-400">
                <span>In-Flight Pipeline</span>
                <Clock className="h-4 w-4 text-amber-400" />
              </div>
              <div className="mt-3 text-3xl font-bold text-amber-400">{stats.processing}</div>
              <p className="mt-1 text-xs text-gray-500">Scanning / Remediating / Testing</p>
            </div>

            <div className="rounded-2xl border border-white/[0.08] bg-[#101319] p-5">
              <div className="flex items-center justify-between text-xs text-gray-400">
                <span>Deployment Success Rate</span>
                <Sparkles className="h-4 w-4 text-indigo-400" />
              </div>
              <div className="mt-3 text-3xl font-bold text-white">{stats.rate}%</div>
              <p className="mt-1 text-xs text-gray-500">Automated fix pass rate</p>
            </div>
          </div>
        </section>

        {/* Filter and Search Bar */}
        <div className="mb-6 flex flex-wrap items-center justify-between gap-4 rounded-xl border border-white/[0.08] bg-[#101319] p-4">
          <div className="flex items-center gap-2">
            {(["ALL", "Deployed", "Processing", "Failed"] as const).map((status) => (
              <button
                key={status}
                onClick={() => setStatusFilter(status)}
                className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-all ${
                  statusFilter === status
                    ? "bg-white/10 text-white shadow-sm"
                    : "text-gray-400 hover:bg-white/[0.04] hover:text-gray-200"
                }`}
              >
                {status}
              </button>
            ))}
          </div>

          <div className="relative w-full max-w-xs">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-gray-500" />
            <input
              type="text"
              placeholder="Search projects or repositories..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full rounded-xl border border-white/10 bg-black/40 pl-9 pr-3 py-2 text-xs text-white placeholder-gray-500 outline-none focus:border-cyan-500"
            />
          </div>
        </div>

        {/* Project Cards Grid */}
        {loading ? (
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="h-56 animate-pulse rounded-2xl border border-white/[0.08] bg-[#101319] p-6"
              />
            ))}
          </div>
        ) : filteredProjects.length === 0 ? (
          <div className="rounded-2xl border border-white/[0.08] bg-[#101319] p-12 text-center">
            <FolderGit2 className="mx-auto h-12 w-12 text-gray-500" />
            <h3 className="mt-4 text-base font-semibold text-white">No deployments found</h3>
            <p className="mt-2 text-xs text-gray-400">
              Get started by connecting a GitHub repository to trigger the automated scanner.
            </p>
            <Link
              href="/projects/new"
              className="mt-6 inline-flex items-center gap-2 rounded-xl bg-cyan-600 px-4 py-2 text-xs font-semibold text-white hover:bg-cyan-500"
            >
              <Plus className="h-4 w-4" />
              New Deployment
            </Link>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-6 pb-20 sm:grid-cols-2 lg:grid-cols-3">
            {filteredProjects.map((project) => (
              <motion.div
                key={project.id}
                layout
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.2 }}
              >
                <Link
                  href={`/projects/${project.id}`}
                  className="group relative flex flex-col justify-between overflow-hidden rounded-2xl border border-white/[0.09] bg-[#101319] p-6 transition-all duration-300 hover:-translate-y-1 hover:border-cyan-500/40 hover:bg-[#131620]"
                >
                  <div className="pointer-events-none absolute -right-16 -top-16 h-40 w-40 rounded-full bg-cyan-500/[0.05] blur-3xl transition-all duration-500 group-hover:bg-cyan-500/[0.12]" />

                  <div>
                    <div className="flex items-center justify-between">
                      <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-white/10 bg-white/[0.04] text-cyan-400">
                        <FolderGit2 className="h-5 w-5" />
                      </div>
                      <span
                        className={`rounded-full border px-3 py-1 text-[11px] font-medium tracking-wide ${
                          statusStyles[project.status] || statusStyles.Processing
                        }`}
                      >
                        ● {project.status}
                      </span>
                    </div>

                    <h3 className="mt-5 text-lg font-semibold text-white transition-colors group-hover:text-cyan-300">
                      {project.name}
                    </h3>
                    <p className="mt-1.5 line-clamp-2 text-xs text-gray-400 leading-relaxed">
                      {project.description}
                    </p>
                  </div>

                  <div className="mt-6 border-t border-white/[0.08] pt-4">
                    <div className="flex items-center justify-between font-mono text-[11px] text-gray-500">
                      <span className="truncate max-w-[180px]">{project.repo}</span>
                      <span className="flex items-center gap-1 text-cyan-400 transition-transform group-hover:translate-x-0.5">
                        Open <ArrowUpRight className="h-3.5 w-3.5" />
                      </span>
                    </div>
                  </div>
                </Link>
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </main>
  );
}
