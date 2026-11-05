"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  FolderGit2,
  Lock,
  Globe,
  ArrowRight,
  ArrowLeft,
  ChevronRight,
  Search,
  CheckCircle2,
  GitBranch,
  FolderTree,
  Cpu,
  ShieldCheck,
} from "lucide-react";
import Navbar from "@/components/layout/Navbar";
import RepositoryPickerSkeleton from "@/components/skeletons/RepositoryPickerSkeleton";
import { GithubHandshakeWire } from "@/components/services/GithubHandshakeWire";
import { projectsApi } from "@/lib/api/projectsApi";
import { deploymentsApi } from "@/lib/api/deploymentsApi";
import { RepositoryOption } from "@/lib/api/types";

const WIZARD_STEPS = [
  { id: 1, title: "1. Source Repository" },
  { id: 2, title: "2. Branch & Monorepo Path" },
  { id: 3, title: "3. Framework & Runtime" },
  { id: 4, title: "4. Review & Launch" },
];

export default function NewProjectPage() {
  const router = useRouter();

  const [step, setStep] = useState<1 | 2 | 3 | 4>(1);
  const [repositories, setRepositories] = useState<RepositoryOption[]>([]);
  const [loadingRepos, setLoadingRepos] = useState(true);
  const [search, setSearch] = useState("");
  const [selectedRepo, setSelectedRepo] = useState<RepositoryOption | null>(
    null
  );

  // Manual URL fallback
  const [manualRepoUrl, setManualRepoUrl] = useState("");
  const [inputMode, setInputMode] = useState<"SELECT" | "MANUAL">("SELECT");

  // Step 2: Branch & Monorepo directory
  const [branch, setBranch] = useState("main");
  const [rootDir, setRootDir] = useState("./");
  const [projectName, setProjectName] = useState("");
  const [description, setDescription] = useState("");

  // Step 3: Framework & Runtime
  const [frameworkPreset, setFrameworkPreset] = useState("AUTO");
  const [requireManualGate, setRequireManualGate] = useState(true);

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
          setBranch(list[0].default_branch || "main");
          setProjectName(
            list[0].full_name.split("/")[1] || list[0].full_name
          );
          setDescription(
            list[0].description || "Automated cloud deployment workspace"
          );
        } else {
          // If no connected repositories, default to manual URL input mode
          setInputMode("MANUAL");
        }
      } catch {
        setInputMode("MANUAL");
      } finally {
        setLoadingRepos(false);
      }
    };
    fetchRepos();
  }, []);

  const filteredRepos = repositories.filter((r) =>
    r.full_name.toLowerCase().includes(search.toLowerCase())
  );

  const handleSelectRepo = (repo: RepositoryOption) => {
    setSelectedRepo(repo);
    setBranch(repo.default_branch || "main");
    setProjectName(repo.full_name.split("/")[1] || repo.full_name);
    setDescription(repo.description || "Automated cloud deployment workspace");
  };

  const targetRepo =
    inputMode === "SELECT" ? selectedRepo?.full_name : manualRepoUrl.trim();

  const handleCreate = async () => {
    setError("");
    if (!targetRepo) {
      setError("Please select or enter a valid GitHub repository.");
      return;
    }
    if (!projectName.trim()) {
      setError("Please enter a project name.");
      return;
    }

    setIsSubmitting(true);
    try {
      try {
        const record = await deploymentsApi.orchestrate({
          repository: {
            full_name: targetRepo.replace(/^https?:\/\/github\.com\//, ""),
          },
          target_revision: branch,
          require_manual_approval: requireManualGate,
        });
        router.push(`/projects/${record.deployment_id}`);
        return;
      } catch {
        const created = await projectsApi.create({
          name: projectName.trim(),
          description: description.trim() || "Cloud deployment project",
          repo_url: targetRepo,
        });
        router.push(`/projects/${created.id}`);
      }
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : "Failed to initialize deployment."
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <main className="min-h-screen bg-[#09090b] text-zinc-100">
      <Navbar />

      <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6">
        {/* Breadcrumb */}
        <div className="flex items-center gap-1.5 font-mono text-xs text-zinc-400">
          <Link href="/projects" className="hover:text-zinc-100">
            Projects
          </Link>
          <ChevronRight className="h-3.5 w-3.5 text-zinc-600" />
          <span className="text-zinc-200">New Project Wizard</span>
        </div>

        <h1 className="mt-2 text-xl font-semibold tracking-tight text-zinc-100">
          Import Git Repository
        </h1>
        <p className="mt-1 text-xs text-zinc-400">
          Configure source repository, monorepo root directory, and pre-deployment gate policies.
        </p>

        {/* 4-Step Progress Bar */}
        <div className="mt-6 grid grid-cols-2 gap-2 sm:grid-cols-4">
          {WIZARD_STEPS.map((s) => {
            const isCompleted = step > s.id;
            const isCurrent = step === s.id;
            return (
              <button
                key={s.id}
                type="button"
                onClick={() => setStep(s.id as 1 | 2 | 3 | 4)}
                className={`flex items-center justify-between rounded-md border px-3 py-2 text-left text-xs font-medium transition-colors ${
                  isCurrent
                    ? "border-zinc-500 bg-zinc-900 text-zinc-100"
                    : isCompleted
                    ? "border-zinc-800 bg-[#121215] text-emerald-400"
                    : "border-zinc-800/80 bg-[#0c0c0e] text-zinc-500"
                }`}
              >
                <span className="truncate">{s.title}</span>
                {isCompleted && <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />}
              </button>
            );
          })}
        </div>

        {error && (
          <div className="mt-4 rounded-md border border-red-500/30 bg-red-950/20 p-3 text-xs text-red-300">
            {error}
          </div>
        )}

        {/* Step 1: Repository Selection */}
        {step === 1 && (
          <div className="mt-5 space-y-5">
            <GithubHandshakeWire compact />
            <div className="rounded-lg border border-zinc-800 bg-[#121215] p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-800 pb-3">
              <div>
                <h2 className="text-sm font-semibold text-zinc-100">
                  Select GitHub Repository
                </h2>
                <p className="text-xs text-zinc-400">
                  Choose from authorized GitHub App installations or provide a Git URL.
                </p>
              </div>
              <div className="inline-flex rounded-md border border-zinc-800 bg-zinc-950 p-0.5 text-xs">
                <button
                  type="button"
                  onClick={() => setInputMode("SELECT")}
                  className={`rounded px-2.5 py-1 font-medium ${
                    inputMode === "SELECT"
                      ? "bg-zinc-800 text-zinc-100"
                      : "text-zinc-400 hover:text-zinc-200"
                  }`}
                >
                  GitHub App
                </button>
                <button
                  type="button"
                  onClick={() => setInputMode("MANUAL")}
                  className={`rounded px-2.5 py-1 font-medium ${
                    inputMode === "MANUAL"
                      ? "bg-zinc-800 text-zinc-100"
                      : "text-zinc-400 hover:text-zinc-200"
                  }`}
                >
                  Git URL
                </button>
              </div>
            </div>

            {inputMode === "SELECT" ? (
              <div className="mt-4">
                <div className="relative mb-3">
                  <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-zinc-500" />
                  <input
                    type="text"
                    placeholder="Filter repositories..."
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    className="h-8 w-full rounded-md border border-zinc-800 bg-[#09090b] pl-8 pr-3 text-xs text-zinc-100 placeholder-zinc-500 focus:border-zinc-600 focus:outline-none"
                  />
                </div>

                <div className="max-h-72 divide-y divide-zinc-800/80 overflow-y-auto rounded-md border border-zinc-800 bg-[#09090b]">
                  {loadingRepos ? (
                    <div className="p-3">
                      <RepositoryPickerSkeleton count={4} />
                    </div>
                  ) : (
                    filteredRepos.map((repo) => {
                      const active = selectedRepo?.id === repo.id;
                      return (
                        <button
                          key={repo.id}
                          type="button"
                          onClick={() => handleSelectRepo(repo)}
                          className={`flex w-full items-center justify-between px-3.5 py-2.5 text-left text-xs transition-colors ${
                            active
                              ? "bg-zinc-800/90 text-zinc-100"
                              : "text-zinc-300 hover:bg-zinc-900"
                          }`}
                        >
                          <div className="flex items-center gap-2.5">
                            <FolderGit2 className="h-4 w-4 text-zinc-400" />
                            <div>
                              <span className="font-mono font-medium">
                                {repo.full_name}
                              </span>
                              <span className="ml-2 inline-flex items-center gap-1 rounded border border-zinc-700 bg-zinc-900 px-1.5 py-0.2 text-[10px] text-zinc-400">
                                {repo.private ? (
                                  <>
                                    <Lock className="h-2.5 w-2.5" /> Private
                                  </>
                                ) : (
                                  <>
                                    <Globe className="h-2.5 w-2.5" /> Public
                                  </>
                                )}
                              </span>
                            </div>
                          </div>
                          {active && (
                            <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                          )}
                        </button>
                      );
                    })
                  )}
                </div>
              </div>
            ) : (
              <div className="mt-4">
                <label className="mb-1.5 block text-xs font-medium text-zinc-300">
                  Repository URL or Owner/Repo Slug
                </label>
                <input
                  type="text"
                  placeholder="https://github.com/organization/service-repo"
                  value={manualRepoUrl}
                  onChange={(e) => {
                    setManualRepoUrl(e.target.value);
                    const parts = e.target.value.split("/").filter(Boolean);
                    if (parts.length > 0) {
                      setProjectName(
                        parts[parts.length - 1].replace(".git", "")
                      );
                    }
                  }}
                  className="h-9 w-full rounded-md border border-zinc-800 bg-[#09090b] px-3 font-mono text-xs text-zinc-100 placeholder-zinc-500 focus:border-zinc-600 focus:outline-none"
                />
              </div>
            )}

            <div className="mt-5 flex justify-end">
              <button
                type="button"
                onClick={() => setStep(2)}
                className="inline-flex h-8 items-center gap-1.5 rounded-md bg-zinc-100 px-4 text-xs font-semibold text-zinc-950 hover:bg-white"
              >
                <span>Continue</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
            </div>
          </div>
        )}

        {/* Step 2: Branch & Monorepo Configuration */}
        {step === 2 && (
          <div className="mt-5 space-y-4 rounded-lg border border-zinc-800 bg-[#121215] p-5">
            <h2 className="border-b border-zinc-800 pb-3 text-sm font-semibold text-zinc-100">
              Project Metadata & Monorepo Scope
            </h2>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-zinc-300">
                  Project Name
                </label>
                <input
                  type="text"
                  value={projectName}
                  onChange={(e) => setProjectName(e.target.value)}
                  placeholder="fastapi-gateway"
                  className="h-9 w-full rounded-md border border-zinc-800 bg-[#09090b] px-3 text-xs text-zinc-100 focus:border-zinc-600 focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 flex items-center gap-1.5 text-xs font-medium text-zinc-300">
                  <GitBranch className="h-3.5 w-3.5 text-zinc-400" />
                  <span>Production Branch</span>
                </label>
                <input
                  type="text"
                  value={branch}
                  onChange={(e) => setBranch(e.target.value)}
                  placeholder="main"
                  className="h-9 w-full rounded-md border border-zinc-800 bg-[#09090b] px-3 font-mono text-xs text-zinc-100 focus:border-zinc-600 focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="mb-1 flex items-center gap-1.5 text-xs font-medium text-zinc-300">
                <FolderTree className="h-3.5 w-3.5 text-zinc-400" />
                <span>Root Directory (Monorepo Subfolder)</span>
              </label>
              <input
                type="text"
                value={rootDir}
                onChange={(e) => setRootDir(e.target.value)}
                placeholder="./ or apps/backend"
                className="h-9 w-full rounded-md border border-zinc-800 bg-[#09090b] px-3 font-mono text-xs text-zinc-100 focus:border-zinc-600 focus:outline-none"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-300">
                Description
              </label>
              <input
                type="text"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Production microservice..."
                className="h-9 w-full rounded-md border border-zinc-800 bg-[#09090b] px-3 text-xs text-zinc-100 focus:border-zinc-600 focus:outline-none"
              />
            </div>

            <div className="flex justify-between pt-2">
              <button
                type="button"
                onClick={() => setStep(1)}
                className="inline-flex h-8 items-center gap-1.5 rounded-md border border-zinc-800 bg-zinc-900 px-3 text-xs text-zinc-300 hover:text-white"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                <span>Back</span>
              </button>
              <button
                type="button"
                onClick={() => setStep(3)}
                className="inline-flex h-8 items-center gap-1.5 rounded-md bg-zinc-100 px-4 text-xs font-semibold text-zinc-950 hover:bg-white"
              >
                <span>Continue</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        )}

        {/* Step 3: Framework & Runtime Policy */}
        {step === 3 && (
          <div className="mt-5 space-y-4 rounded-lg border border-zinc-800 bg-[#121215] p-5">
            <h2 className="border-b border-zinc-800 pb-3 text-sm font-semibold text-zinc-100">
              Framework Detection & Governance Gate
            </h2>

            <div>
              <label className="mb-2 flex items-center gap-1.5 text-xs font-medium text-zinc-300">
                <Cpu className="h-3.5 w-3.5 text-zinc-400" />
                <span>Build & Runtime Preset</span>
              </label>
              <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
                {[
                  { id: "AUTO", label: "Auto-Detect (AST)" },
                  { id: "FASTAPI", label: "Python / FastAPI" },
                  { id: "NEXTJS", label: "Node / Next.js" },
                  { id: "DOCKER", label: "Dockerfile" },
                ].map((preset) => (
                  <button
                    key={preset.id}
                    type="button"
                    onClick={() => setFrameworkPreset(preset.id)}
                    className={`rounded-md border p-3 text-left text-xs font-medium transition-colors ${
                      frameworkPreset === preset.id
                        ? "border-zinc-500 bg-zinc-800 text-zinc-100"
                        : "border-zinc-800 bg-[#09090b] text-zinc-400 hover:border-zinc-700"
                    }`}
                  >
                    {preset.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="rounded-md border border-zinc-800 bg-[#09090b] p-3.5">
              <label className="flex cursor-pointer items-center justify-between gap-3">
                <span className="flex items-center gap-2.5 text-xs">
                  <ShieldCheck className="h-4 w-4 text-amber-400" />
                  <span>
                    <strong className="block font-semibold text-zinc-200">
                      Require Pre-Deployment Manual Sign-Off Gate
                    </strong>
                    <span className="text-zinc-400">
                      Halt pipeline in AWAITING_APPROVAL so operators can inspect SHA-256 digest and AI diffs before container launch.
                    </span>
                  </span>
                </span>
                <input
                  type="checkbox"
                  checked={requireManualGate}
                  onChange={(e) => setRequireManualGate(e.target.checked)}
                  className="h-4 w-4 accent-zinc-100"
                />
              </label>
            </div>

            <div className="flex justify-between pt-2">
              <button
                type="button"
                onClick={() => setStep(2)}
                className="inline-flex h-8 items-center gap-1.5 rounded-md border border-zinc-800 bg-zinc-900 px-3 text-xs text-zinc-300 hover:text-white"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                <span>Back</span>
              </button>
              <button
                type="button"
                onClick={() => setStep(4)}
                className="inline-flex h-8 items-center gap-1.5 rounded-md bg-zinc-100 px-4 text-xs font-semibold text-zinc-950 hover:bg-white"
              >
                <span>Review Configuration</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        )}

        {/* Step 4: Review & Launch */}
        {step === 4 && (
          <div className="mt-5 space-y-4 rounded-lg border border-zinc-800 bg-[#121215] p-5">
            <h2 className="border-b border-zinc-800 pb-3 text-sm font-semibold text-zinc-100">
              Review & Initialize Pipeline
            </h2>

            <div className="divide-y divide-zinc-800/80 rounded-md border border-zinc-800 bg-[#09090b] text-xs">
              <div className="flex justify-between px-4 py-2.5">
                <span className="text-zinc-400">Project Name</span>
                <span className="font-semibold text-zinc-100">
                  {projectName || "Untitled"}
                </span>
              </div>
              <div className="flex justify-between px-4 py-2.5">
                <span className="text-zinc-400">Source Repository</span>
                <span className="font-mono text-zinc-200">
                  {targetRepo || "Not selected"}
                </span>
              </div>
              <div className="flex justify-between px-4 py-2.5">
                <span className="text-zinc-400">Branch & Root Path</span>
                <span className="font-mono text-zinc-200">
                  {branch} ({rootDir})
                </span>
              </div>
              <div className="flex justify-between px-4 py-2.5">
                <span className="text-zinc-400">Runtime Preset</span>
                <span className="font-mono text-zinc-200">
                  {frameworkPreset}
                </span>
              </div>
              <div className="flex justify-between px-4 py-2.5">
                <span className="text-zinc-400">Manual Sign-Off Gate</span>
                <span className="font-mono text-emerald-400">
                  {requireManualGate ? "Enabled" : "Auto-Deploy"}
                </span>
              </div>
            </div>

            <div className="flex justify-between pt-2">
              <button
                type="button"
                onClick={() => setStep(3)}
                className="inline-flex h-8 items-center gap-1.5 rounded-md border border-zinc-800 bg-zinc-900 px-3 text-xs text-zinc-300 hover:text-white"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                <span>Back</span>
              </button>
              <button
                type="button"
                disabled={isSubmitting}
                onClick={handleCreate}
                className="inline-flex h-8 items-center gap-1.5 rounded-md bg-zinc-100 px-4 text-xs font-semibold text-zinc-950 hover:bg-white disabled:opacity-50"
              >
                <span>
                  {isSubmitting
                    ? "Initializing Pipeline..."
                    : "Initialize & Scan Repository"}
                </span>
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        )}
      </div>
    </main>
  );
}
