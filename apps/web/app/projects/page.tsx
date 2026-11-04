"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  ExternalLink,
  Plus,
  RefreshCw,
  Search,
  FolderGit2,
  GitBranch,
  GitCommit,
  Settings,
  Terminal,
  LayoutGrid,
  List,
} from "lucide-react";
import Navbar from "@/components/layout/Navbar";
import StatusBadge from "@/components/ui/StatusBadge";
import ProjectTableSkeleton from "@/components/skeletons/ProjectTableSkeleton";
import ProjectCardGridSkeleton from "@/components/skeletons/ProjectCardGridSkeleton";
import { projectsApi } from "@/lib/api/projectsApi";
import { Project } from "@/lib/api/types";

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<
    "ALL" | "Deployed" | "Processing" | "Failed"
  >("ALL");
  const [viewMode, setViewMode] = useState<"table" | "grid">("table");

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
      const matchesSearch =
        p.name.toLowerCase().includes(search.toLowerCase()) ||
        p.repo.toLowerCase().includes(search.toLowerCase()) ||
        p.description.toLowerCase().includes(search.toLowerCase());
      const matchesStatus =
        statusFilter === "ALL" || p.status === statusFilter;
      return matchesSearch && matchesStatus;
    });
  }, [projects, search, statusFilter]);

  const counts = useMemo(() => {
    return {
      total: projects.length,
      deployed: projects.filter((p) => p.status === "Deployed").length,
      processing: projects.filter((p) => p.status === "Processing").length,
      failed: projects.filter((p) => p.status === "Failed").length,
    };
  }, [projects]);

  return (
    <main className="min-h-screen bg-[#09090b] text-zinc-100">
      <Navbar />

      <div className="mx-auto max-w-[1440px] px-4 py-6 sm:px-6">
        {/* Page Header */}
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-zinc-800 pb-5">
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-zinc-100">
              Projects & Deployments
            </h1>
            <p className="mt-1 text-xs text-zinc-400">
              High-density operational catalog of connected GitHub repositories, sandbox runs, and live production endpoints.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={fetchProjects}
              disabled={loading}
              className="inline-flex h-8 items-center gap-1.5 rounded-md border border-zinc-800 bg-[#121215] px-3 text-xs font-medium text-zinc-300 transition-colors hover:border-zinc-700 hover:bg-zinc-900 hover:text-white disabled:opacity-50"
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`}
              />
              <span>Refresh</span>
            </button>

            <Link
              href="/projects/new"
              className="inline-flex h-8 items-center gap-1.5 rounded-md bg-zinc-100 px-3 text-xs font-semibold text-zinc-950 transition-colors hover:bg-white"
            >
              <Plus className="h-3.5 w-3.5" />
              <span>New Project</span>
            </Link>
          </div>
        </div>

        {/* Summary Metrics Ribbon */}
        <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
          <div className="rounded-lg border border-zinc-800 bg-[#121215] px-4 py-3">
            <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">
              Total Projects
            </span>
            <p className="mt-1 font-mono text-xl font-semibold text-zinc-100">
              {counts.total}
            </p>
          </div>
          <div className="rounded-lg border border-zinc-800 bg-[#121215] px-4 py-3">
            <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">
              Healthy Production
            </span>
            <p className="mt-1 font-mono text-xl font-semibold text-emerald-400">
              {counts.deployed}
            </p>
          </div>
          <div className="rounded-lg border border-zinc-800 bg-[#121215] px-4 py-3">
            <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">
              Active Pipelines
            </span>
            <p className="mt-1 font-mono text-xl font-semibold text-blue-400">
              {counts.processing}
            </p>
          </div>
          <div className="rounded-lg border border-zinc-800 bg-[#121215] px-4 py-3">
            <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">
              Attention Required
            </span>
            <p className="mt-1 font-mono text-xl font-semibold text-red-400">
              {counts.failed}
            </p>
          </div>
        </div>

        {/* Filter & Search Bar */}
        <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-1 items-center gap-2">
            <div className="relative w-full max-w-sm">
              <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-zinc-500" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Filter by project, repository, or description..."
                className="h-8 w-full rounded-md border border-zinc-800 bg-[#121215] pl-8 pr-3 text-xs text-zinc-100 placeholder-zinc-500 focus:border-zinc-700 focus:outline-none"
              />
            </div>

            <div className="hidden items-center gap-1 rounded-md border border-zinc-800 bg-[#121215] p-0.5 sm:flex">
              {(["ALL", "Deployed", "Processing", "Failed"] as const).map(
                (status) => (
                  <button
                    key={status}
                    type="button"
                    onClick={() => setStatusFilter(status)}
                    className={`rounded px-2.5 py-1 text-xs font-medium transition-colors ${
                      statusFilter === status
                        ? "bg-zinc-800 text-zinc-100"
                        : "text-zinc-400 hover:text-zinc-200"
                    }`}
                  >
                    {status === "ALL" ? "All" : status}
                  </button>
                )
              )}
            </div>
          </div>

          <div className="inline-flex rounded-md border border-zinc-800 bg-[#121215] p-0.5">
            <button
              type="button"
              onClick={() => setViewMode("table")}
              aria-label="Table view"
              className={`rounded p-1.5 transition-colors ${
                viewMode === "table"
                  ? "bg-zinc-800 text-zinc-100"
                  : "text-zinc-400 hover:text-zinc-200"
              }`}
            >
              <List className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setViewMode("grid")}
              aria-label="Grid view"
              className={`rounded p-1.5 transition-colors ${
                viewMode === "grid"
                  ? "bg-zinc-800 text-zinc-100"
                  : "text-zinc-400 hover:text-zinc-200"
              }`}
            >
              <LayoutGrid className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        {/* Projects List / Grid */}
        <div className="mt-4">
          {loading ? (
            viewMode === "table" ? (
              <ProjectTableSkeleton rows={5} />
            ) : (
              <ProjectCardGridSkeleton count={6} />
            )
          ) : filteredProjects.length === 0 ? (
            <div className="rounded-lg border border-zinc-800 bg-[#121215] py-16 text-center">
              <FolderGit2 className="mx-auto h-7 w-7 text-zinc-500" />
              <h3 className="mt-3 text-sm font-semibold text-zinc-200">
                No matching projects found
              </h3>
              <p className="mt-1 text-xs text-zinc-400">
                Connect a GitHub repository to start automated readiness scanning and sandbox testing.
              </p>
              <Link
                href="/projects/new"
                className="mt-4 inline-flex h-8 items-center gap-1.5 rounded-md bg-zinc-100 px-3 text-xs font-semibold text-zinc-950 hover:bg-white"
              >
                <Plus className="h-3.5 w-3.5" />
                <span>Import Repository</span>
              </Link>
            </div>
          ) : viewMode === "table" ? (
            <div className="overflow-x-auto rounded-lg border border-zinc-800 bg-[#121215]">
              <table className="w-full border-collapse text-left text-[13px]">
                <thead>
                  <tr className="border-b border-zinc-800 bg-[#0c0c0e] text-[11px] font-medium uppercase tracking-wider text-zinc-400">
                    <th className="px-4 py-2.5">Project</th>
                    <th className="px-4 py-2.5">Repository</th>
                    <th className="px-4 py-2.5">Revision</th>
                    <th className="px-4 py-2.5">Status</th>
                    <th className="px-4 py-2.5">Updated</th>
                    <th className="px-4 py-2.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800/80">
                  {filteredProjects.map((project) => (
                    <tr
                      key={project.id}
                      className="h-11 transition-colors hover:bg-[#18181b]"
                    >
                      <td className="px-4 py-2.5">
                        <Link
                          href={`/projects/${project.id}`}
                          className="font-semibold text-zinc-100 hover:underline"
                        >
                          {project.name}
                        </Link>
                        <p className="max-w-xs truncate text-xs text-zinc-400">
                          {project.description}
                        </p>
                      </td>
                      <td className="px-4 py-2.5 font-mono text-xs text-zinc-300">
                        <span className="inline-flex items-center gap-1.5">
                          <FolderGit2 className="h-3.5 w-3.5 text-zinc-500" />
                          <span>{project.repo}</span>
                        </span>
                      </td>
                      <td className="px-4 py-2.5 font-mono text-xs text-zinc-400">
                        <span className="inline-flex items-center gap-2">
                          <span className="inline-flex items-center gap-1">
                            <GitBranch className="h-3 w-3 text-zinc-500" />
                            <span>main</span>
                          </span>
                          <span className="inline-flex items-center gap-1 rounded border border-zinc-800 bg-zinc-950 px-1.5 py-0.5 text-[11px] text-zinc-300">
                            <GitCommit className="h-3 w-3 text-zinc-500" />
                            <span>e4b819f</span>
                          </span>
                        </span>
                      </td>
                      <td className="px-4 py-2.5">
                        <StatusBadge
                          state={project.state || project.status}
                          size="sm"
                        />
                      </td>
                      <td className="px-4 py-2.5 font-mono text-xs text-zinc-400">
                        {project.updated}
                      </td>
                      <td className="px-4 py-2.5 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <Link
                            href={`/projects/${project.id}/deploy`}
                            className="inline-flex h-7 items-center gap-1 rounded border border-zinc-800 bg-zinc-900 px-2 text-xs text-zinc-300 hover:border-zinc-700 hover:text-white"
                          >
                            <Terminal className="h-3 w-3" />
                            <span>Console</span>
                          </Link>
                          {project.url && (
                            <a
                              href={project.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              aria-label={`Open ${project.name}`}
                              className="inline-flex h-7 items-center gap-1 rounded border border-zinc-800 bg-zinc-900 px-2 text-xs text-zinc-300 hover:border-zinc-700 hover:text-white"
                            >
                              <ExternalLink className="h-3 w-3" />
                            </a>
                          )}
                          <Link
                            href={`/projects/${project.id}/settings`}
                            aria-label={`${project.name} settings`}
                            className="inline-flex h-7 items-center rounded border border-zinc-800 bg-zinc-900 px-2 text-xs text-zinc-400 hover:border-zinc-700 hover:text-zinc-200"
                          >
                            <Settings className="h-3 w-3" />
                          </Link>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {filteredProjects.map((project) => (
                <div
                  key={project.id}
                  className="flex flex-col justify-between rounded-lg border border-zinc-800 bg-[#121215] p-4 transition-colors hover:border-zinc-700"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <Link
                        href={`/projects/${project.id}`}
                        className="text-sm font-semibold text-zinc-100 hover:underline"
                      >
                        {project.name}
                      </Link>
                      <StatusBadge
                        state={project.state || project.status}
                        size="sm"
                      />
                    </div>
                    <p className="mt-1 font-mono text-xs text-zinc-400">
                      {project.repo}
                    </p>
                    <p className="mt-2 line-clamp-2 text-xs text-zinc-400">
                      {project.description}
                    </p>
                  </div>

                  <div className="mt-4 flex items-center justify-between border-t border-zinc-800/80 pt-3 text-xs">
                    <span className="font-mono text-[11px] text-zinc-500">
                      Updated {project.updated}
                    </span>
                    <div className="flex items-center gap-1.5">
                      <Link
                        href={`/projects/${project.id}`}
                        className="rounded border border-zinc-800 bg-zinc-900 px-2.5 py-1 text-xs font-medium text-zinc-200 hover:border-zinc-700 hover:text-white"
                      >
                        Open Cockpit
                      </Link>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </main>
  );
}
