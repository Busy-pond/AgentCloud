"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { motion } from "motion/react";
import {
  FolderGit2,
  Lock,
  Globe,
  Sparkles,
  ArrowRight,
  ChevronRight,
  Plus,
  Search,
  CheckCircle2,
  Terminal,
} from "lucide-react";
import Navbar from "@/components/layout/Navbar";
import { projectsApi } from "@/lib/api/projectsApi";
import { deploymentsApi } from "@/lib/api/deploymentsApi";
import { RepositoryOption } from "@/lib/api/types";

export default function NewProjectPage() {
  const router = useRouter();

  const [repositories, setRepositories] = useState<RepositoryOption[]>([]);
  const [loadingRepos, setLoadingRepos] = useState(true);
  const [search, setSearch] = useState("");
  const [selectedRepo, setSelectedRepo] = useState<RepositoryOption | null>(null);

  // Manual input fallback
  const [manualRepoUrl, setManualRepoUrl] = useState("");
  const [inputMode, setInputMode] = useState<"SELECT" | "MANUAL">("SELECT");

  const [projectName, setProjectName] = useState("");
  const [description, setDescription] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchRepos = async () => {
      setLoadingRepos(true);
      try {
        const list = await projectsApi.listRepositories();
        setRepositories(list);
        if (list.length > 0) {
          setSelectedRepo(list[0]);
          setProjectName(list[0].full_name.split("/")[1] || list[0].full_name);
          setDescription(list[0].description || "Automated cloud deployment");
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoadingRepos(false);
      }
    };

    fetchRepos();
  }, []);

  const handleSelectRepo = (repo: RepositoryOption) => {
    setSelectedRepo(repo);
    setProjectName(repo.full_name.split("/")[1] || repo.full_name);
    setDescription(repo.description || "Automated cloud deployment");
  };

  const filteredRepos = repositories.filter(
    (r) =>
      r.full_name.toLowerCase().includes(search.toLowerCase()) ||
      (r.description && r.description.toLowerCase().includes(search.toLowerCase()))
  );

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    const targetRepoName =
      inputMode === "SELECT" && selectedRepo
        ? selectedRepo.full_name
        : manualRepoUrl.replace(/^https?:\/\/github\.com\//, "").replace(/\.git$/, "");

    if (!targetRepoName) {
      setError("Please select or enter a valid GitHub repository.");
      return;
    }

    setIsSubmitting(true);
    try {
      const res = await deploymentsApi.orchestrate({
        repository: {
          full_name: targetRepoName,
          name: projectName || targetRepoName.split("/")[1] || targetRepoName,
        },
        require_manual_approval: true,
      });

      // Navigate to the newly orchestrated deployment cockpit
      router.push(`/projects/${res.deployment_id}/deploy`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to orchestrate deployment pipeline");
      setIsSubmitting(false);
    }
  };

  return (
    <main className="min-h-screen bg-[#090a0d] text-white">
      {/* Background Glow */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute left-1/2 top-0 h-[400px] w-[600px] -translate-x-1/2 rounded-full bg-cyan-500/[0.05] blur-[120px]" />
      </div>

      <div className="relative z-10 mx-auto max-w-[1440px] px-6 sm:px-10 lg:px-16">
        <Navbar />

        {/* Header Section */}
        <section className="pb-8 pt-8">
          <div className="flex items-center gap-2 font-mono text-xs text-gray-400">
            <Link href="/projects" className="hover:text-white transition-colors">
              Projects
            </Link>
            <ChevronRight className="h-3.5 w-3.5 text-gray-600" />
            <span className="text-cyan-400">New Deployment</span>
          </div>

          <h1 className="mt-3 text-2xl font-bold tracking-tight text-white sm:text-3xl">
            Connect Repository & Launch Pipeline
          </h1>
          <p className="mt-1 text-sm text-gray-400">
            AgentCloud will scan your repository, detect frameworks, synthesize container fixes, and test in a sandbox.
          </p>
        </section>

        {/* Form Container */}
        <form onSubmit={handleSubmit} className="max-w-3xl space-y-8 pb-20">
          {error && (
            <div className="rounded-xl border border-rose-500/30 bg-rose-950/30 p-4 text-xs text-rose-300">
              {error}
            </div>
          )}

          {/* Mode Selector */}
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setInputMode("SELECT")}
              className={`rounded-xl px-4 py-2 text-xs font-semibold transition-all ${
                inputMode === "SELECT"
                  ? "bg-white/10 text-white shadow-sm"
                  : "text-gray-400 hover:text-white"
              }`}
            >
              GitHub Connected Repositories
            </button>
            <button
              type="button"
              onClick={() => setInputMode("MANUAL")}
              className={`rounded-xl px-4 py-2 text-xs font-semibold transition-all ${
                inputMode === "MANUAL"
                  ? "bg-white/10 text-white shadow-sm"
                  : "text-gray-400 hover:text-white"
              }`}
            >
              Manual URL Input
            </button>
          </div>

          {/* Repo Selection Box */}
          {inputMode === "SELECT" ? (
            <div className="rounded-2xl border border-white/[0.08] bg-[#101319] p-6 shadow-xl">
              <div className="flex flex-wrap items-center justify-between gap-4 border-b border-white/[0.08] pb-4">
                <span className="text-sm font-semibold text-white">Select a Repository</span>
                <div className="relative w-full max-w-xs">
                  <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-gray-500" />
                  <input
                    type="text"
                    placeholder="Search repositories..."
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    className="w-full rounded-xl border border-white/10 bg-black/40 pl-8 pr-3 py-1.5 text-xs text-white placeholder-gray-500 outline-none focus:border-cyan-500"
                  />
                </div>
              </div>

              {loadingRepos ? (
                <div className="py-12 text-center text-xs text-gray-500">Loading repositories...</div>
              ) : (
                <div className="mt-4 max-h-72 space-y-2 overflow-y-auto pr-1">
                  {filteredRepos.map((repo) => (
                    <div
                      key={repo.id}
                      onClick={() => handleSelectRepo(repo)}
                      className={`cursor-pointer flex items-center justify-between rounded-xl border p-3 transition-all ${
                        selectedRepo?.id === repo.id
                          ? "border-cyan-500/60 bg-cyan-950/20 text-white"
                          : "border-white/[0.05] bg-[#0c0e14] text-gray-300 hover:border-white/10"
                      }`}
                    >
                      <div className="flex items-center gap-3">
                        <FolderGit2 className="h-4 w-4 text-cyan-400" />
                        <div>
                          <div className="font-mono text-xs font-semibold">{repo.full_name}</div>
                          {repo.description && (
                            <div className="text-[11px] text-gray-400 truncate max-w-md">
                              {repo.description}
                            </div>
                          )}
                        </div>
                      </div>

                      <div className="flex items-center gap-2">
                        {repo.private ? (
                          <span className="flex items-center gap-1 rounded bg-white/[0.04] px-2 py-0.5 text-[10px] text-gray-400">
                            <Lock className="h-2.5 w-2.5" /> Private
                          </span>
                        ) : (
                          <span className="flex items-center gap-1 rounded bg-white/[0.04] px-2 py-0.5 text-[10px] text-gray-400">
                            <Globe className="h-2.5 w-2.5" /> Public
                          </span>
                        )}
                        {selectedRepo?.id === repo.id && (
                          <CheckCircle2 className="h-4 w-4 text-cyan-400" />
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div className="rounded-2xl border border-white/[0.08] bg-[#101319] p-6 shadow-xl">
              <label className="block text-xs font-medium text-gray-300">GitHub Repository URL</label>
              <input
                type="text"
                placeholder="https://github.com/organization/repository"
                value={manualRepoUrl}
                onChange={(e) => setManualRepoUrl(e.target.value)}
                className="mt-2 w-full rounded-xl border border-white/10 bg-black/40 px-3.5 py-2.5 text-xs font-mono text-white placeholder-gray-500 outline-none focus:border-cyan-500"
              />
            </div>
          )}

          {/* Project Details */}
          <div className="rounded-2xl border border-white/[0.08] bg-[#101319] p-6 shadow-xl space-y-4">
            <h3 className="text-sm font-semibold text-white">Project Metadata</h3>

            <div>
              <label className="block text-xs font-medium text-gray-300">Workspace Display Name</label>
              <input
                type="text"
                required
                value={projectName}
                onChange={(e) => setProjectName(e.target.value)}
                className="mt-1 w-full rounded-xl border border-white/10 bg-black/40 px-3.5 py-2.5 text-xs text-white outline-none focus:border-cyan-500"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-gray-300">Description</label>
              <textarea
                rows={2}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="mt-1 w-full rounded-xl border border-white/10 bg-black/40 px-3.5 py-2.5 text-xs text-white outline-none focus:border-cyan-500"
              />
            </div>
          </div>

          {/* Submit Action */}
          <div className="flex justify-end gap-3 pt-4">
            <Link
              href="/projects"
              className="rounded-xl border border-white/10 px-5 py-2.5 text-xs font-medium text-gray-400 hover:bg-white/[0.04]"
            >
              Cancel
            </Link>
            <button
              type="submit"
              disabled={isSubmitting}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-600 to-indigo-600 px-6 py-2.5 text-xs font-semibold text-white shadow-lg shadow-cyan-950/40 hover:brightness-110 disabled:opacity-50"
            >
              <Terminal className="h-4 w-4" />
              {isSubmitting ? "Launching Pipeline..." : "Start Automated Deployment"}
            </button>
          </div>
        </form>
      </div>
    </main>
  );
}
