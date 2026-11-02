
"use client";

import { useEffect, useMemo, useState, type FormEvent } from "react";
import Link from "next/link";
import Navbar from "@/components/layout/Navbar";
import {
  projects as defaultProjects,
  type Project,
} from "@/lib/projects";
import {
  getProjects,
  initializeProjects,
  saveProjects,
} from "@/lib/projectStorage";

type Repo = {
  id: number;
  name: string;
  owner: string;
  visibility: "Public" | "Private";
  language: string;
  branches: string[];
  updated: string;
};

const demoRepositories: Repo[] = [
  {
    id: 1,
    name: "AgentCloud",
    owner: "srishti-sinha",
    visibility: "Private",
    language: "TypeScript",
    branches: ["main", "development", "frontend"],
    updated: "Updated 2 hours ago",
  },
  {
    id: 2,
    name: "SnapLink",
    owner: "srishti-sinha",
    visibility: "Public",
    language: "Python",
    branches: ["main", "develop"],
    updated: "Updated yesterday",
  },
  {
    id: 3,
    name: "CertiScan",
    owner: "srishti-sinha",
    visibility: "Private",
    language: "TypeScript",
    branches: ["main", "dev"],
    updated: "Updated 3 days ago",
  },
  {
    id: 4,
    name: "AI-Code-Review-Agent",
    owner: "srishti-sinha",
    visibility: "Public",
    language: "Python",
    branches: ["main"],
    updated: "Updated last week",
  },
  {
    id: 5,
    name: "Portfolio",
    owner: "srishti-sinha",
    visibility: "Public",
    language: "TypeScript",
    branches: ["main", "design"],
    updated: "Updated last week",
  },
];

const inputClass =
  "mt-2 w-full rounded-xl border border-white/[0.10] bg-[#0a0d12] px-4 py-3.5 text-sm text-white outline-none transition placeholder:text-[#596273] focus:border-[#899bff]/60 focus:bg-[#10141c]";

export default function NewProjectPage() {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");

  const [frontendRepo, setFrontendRepo] = useState("");
  const [backendRepo, setBackendRepo] = useState("");

  const [frontendBranch, setFrontendBranch] = useState("main");
  const [backendBranch, setBackendBranch] = useState("main");

  const [repoMode, setRepoMode] = useState<"single" | "split">("single");
  const [repoInputMode, setRepoInputMode] = useState<"browser" | "manual">("browser");

  const [connected, setConnected] = useState(false);
  const [connecting, setConnecting] = useState(false);
  const [githubNotice, setGithubNotice] = useState("");

  const [search, setSearch] = useState("");
  const [selectedFrontend, setSelectedFrontend] = useState<Repo | null>(null);
  const [selectedBackend, setSelectedBackend] = useState<Repo | null>(null);

  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    initializeProjects(defaultProjects);
  }, []);

  const filteredRepositories = useMemo(
    () =>
      demoRepositories.filter((repo) =>
        `${repo.name} ${repo.owner} ${repo.language}`
          .toLowerCase()
          .includes(search.toLowerCase())
      ),
    [search]
  );

  const selectedRepositories = [
    frontendRepo.trim(),
    ...(repoMode === "split" ? [backendRepo.trim()] : []),
  ].filter(Boolean);

  function connectGitHub() {
    setConnecting(true);
    setGithubNotice("");

    // Demo frontend connection. Replace with your OAuth flow later.
    window.setTimeout(() => {
      setConnected(true);
      setConnecting(false);
      setGithubNotice(
        "Demo account connected. Repository browsing is now available."
      );
    }, 800);
  }

  function disconnectGitHub() {
    setConnected(false);
    setSelectedFrontend(null);
    setSelectedBackend(null);
    setFrontendRepo("");
    setBackendRepo("");
    setGithubNotice("GitHub account disconnected.");
  }

  function selectRepository(repo: Repo, type: "frontend" | "backend") {
    if (type === "frontend") {
      setSelectedFrontend(repo);
      setFrontendRepo(`https://github.com/${repo.owner}/${repo.name}`);
      setFrontendBranch(repo.branches[0] || "main");
    } else {
      setSelectedBackend(repo);
      setBackendRepo(`https://github.com/${repo.owner}/${repo.name}`);
      setBackendBranch(repo.branches[0] || "main");
    }
    setError("");
  }

  function isValidGitHubUrl(url: string) {
    return /^https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/?$/.test(url.trim());
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");

    const cleanName = name.trim();
    const cleanDescription = description.trim();

    if (!cleanName || !cleanDescription) {
      setError("Please enter a project name and description.");
      return;
    }

    if (selectedRepositories.length === 0) {
      setError("Please add at least one GitHub repository.");
      return;
    }

    if (!selectedRepositories.every(isValidGitHubUrl)) {
      setError(
        "Please enter valid GitHub repository URLs in the format https://github.com/owner/repository."
      );
      return;
    }

    if (
      repoMode === "split" &&
      frontendRepo.trim() === backendRepo.trim()
    ) {
      setError("Frontend and backend repositories must be different.");
      return;
    }

    setSaving(true);

    try {
      const currentProjects = getProjects();

      const newProject: Project = {
        id: crypto.randomUUID(),
        name: cleanName,
        description: cleanDescription,
        status: "Processing",
        updated: "Just now",
        frontendRepo: frontendRepo.trim(),
        backendRepo: repoMode === "split" ? backendRepo.trim() : "",
      };

      saveProjects([...currentProjects, newProject]);

      window.location.href = `/projects/${newProject.id}`;
    } catch {
      setError("Something went wrong while creating your project.");
      setSaving(false);
    }
  }

  const RepositoryBrowser = ({
    type,
  }: {
    type: "frontend" | "backend";
  }) => {
    const selected = type === "frontend" ? selectedFrontend : selectedBackend;

    return (
      <div className="mt-5 rounded-xl border border-white/[0.08] bg-[#090c11] p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="font-serif text-sm text-white">
              {type === "frontend"
                ? "Select frontend repository"
                : "Select backend repository"}
            </p>
            <p className="mt-1 text-xs text-[#737d90]">
              Choose a repository from your connected account.
            </p>
          </div>
          {selected && (
            <span className="rounded-full bg-emerald-400/10 px-3 py-1 text-[10px] text-emerald-300">
              Selected
            </span>
          )}
        </div>

        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search repositories..."
          className={inputClass}
        />

        <div className="mt-4 max-h-[300px] space-y-2 overflow-y-auto">
          {filteredRepositories.map((repo) => {
            const active = selected?.id === repo.id;

            return (
              <button
                key={repo.id}
                type="button"
                onClick={() => selectRepository(repo, type)}
                className={`w-full rounded-xl border p-4 text-left transition ${
                  active
                    ? "border-[#a5b4fc]/40 bg-[#a5b4fc]/[0.08]"
                    : "border-white/[0.08] bg-white/[0.015] hover:border-white/20"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="font-serif text-sm font-semibold text-white">
                      {repo.owner}/{repo.name}
                    </p>
                    <p className="mt-1 text-xs text-[#737d90]">
                      {repo.language} · {repo.updated}
                    </p>
                  </div>

                  <div className="flex items-center gap-2">
                    <span className="rounded-full border border-white/10 px-2.5 py-1 text-[10px] text-[#929aaa]">
                      {repo.visibility}
                    </span>
                    <span className="text-sm text-[#a5b4fc]">
                      {active ? "✓" : "+"}
                    </span>
                  </div>
                </div>
              </button>
            );
          })}

          {filteredRepositories.length === 0 && (
            <p className="py-6 text-center text-xs text-[#737d90]">
              No repositories found.
            </p>
          )}
        </div>

        {selected && (
          <div className="mt-4">
            <label className="font-serif text-xs text-[#c3c9d8]">
              Select branch
            </label>
            <select
              value={
                type === "frontend" ? frontendBranch : backendBranch
              }
              onChange={(e) =>
                type === "frontend"
                  ? setFrontendBranch(e.target.value)
                  : setBackendBranch(e.target.value)
              }
              className={inputClass}
            >
              {selected.branches.map((branch) => (
                <option key={branch} value={branch}>
                  {branch}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>
    );
  };

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#080a0d] text-white">
      <div className="pointer-events-none absolute -left-40 top-40 h-[450px] w-[450px] rounded-full bg-[#102b38]/20 blur-[140px]" />
      <div className="pointer-events-none absolute -right-20 top-[35%] h-[400px] w-[400px] rounded-full bg-[#26346c]/15 blur-[140px]" />

      <div className="relative z-10 mx-auto max-w-[1440px] px-5 pb-20 sm:px-8 lg:px-14">
        <Navbar />

        <section className="pb-10 pt-16 sm:pt-20">
          <div className="mb-7 inline-flex items-center gap-3 rounded-full border border-white/10 bg-white/[0.035] px-5 py-3 font-serif text-xs tracking-[0.16em] text-[#c3c9d8]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#a5b4fc]" />
            BUILD <span className="text-[#525b70]">/</span>
            CONNECT <span className="text-[#525b70]">/</span>
            CREATE
          </div>

          <h1
            className="text-xl font-bold uppercase leading-[2] sm:text-2xl lg:text-3xl"
            style={{ fontFamily: "'Press Start 2P', monospace" }}
          >
            LET&apos;S BUILD
            <br />
            <span className="text-[#a5b4fc]">SOMETHING NEW.</span>
          </h1>

          <p className="mt-6 max-w-2xl font-serif text-base leading-8 text-[#a0a7b5] sm:text-lg">
            Create your project, connect your source code and get ready to
            analyze and deploy with AgentCloud.
          </p>
        </section>

        <section className="grid gap-7 lg:grid-cols-[minmax(0,1fr)_340px] lg:items-start">
          <form
            onSubmit={handleSubmit}
            className="rounded-[22px] border border-white/[0.09] bg-[#0e1014]/90 p-6 backdrop-blur-xl sm:p-9"
          >
            <div className="mb-8 border-b border-white/[0.08] pb-6">
              <p className="font-mono text-[10px] tracking-[0.22em] text-[#899bff]">
                STEP 01 / PROJECT CONFIGURATION
              </p>
              <h2 className="mt-3 font-serif text-2xl font-semibold">
                Project details
              </h2>
              <p className="mt-2 font-serif text-sm text-[#8992a2]">
                Tell us a little about what you&apos;re building.
              </p>
            </div>

            <div className="space-y-6">
              <div>
                <label htmlFor="projectName" className="font-serif text-sm text-[#dce0e9]">
                  Project name <span className="text-[#a5b4fc]">*</span>
                </label>
                <input
                  id="projectName"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. AI Code Review Agent"
                  maxLength={80}
                  required
                  className={inputClass}
                />
              </div>

              <div>
                <label htmlFor="description" className="font-serif text-sm text-[#dce0e9]">
                  Project description <span className="text-[#a5b4fc]">*</span>
                </label>
                <textarea
                  id="description"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Briefly describe what your project does..."
                  rows={4}
                  maxLength={500}
                  required
                  className={`${inputClass} resize-none`}
                />
                <p className="mt-2 text-right text-[10px] text-[#626b7b]">
                  {description.length}/500
                </p>
              </div>
            </div>

            <div className="mb-7 mt-12 border-b border-white/[0.08] pb-6">
              <p className="font-mono text-[10px] tracking-[0.22em] text-[#899bff]">
                STEP 02 / SOURCE CODE
              </p>
              <h2 className="mt-3 font-serif text-2xl font-semibold">
                Connect repositories
              </h2>
              <p className="mt-2 font-serif text-sm leading-6 text-[#8992a2]">
                Connect GitHub or manually add your repository URLs.
              </p>
            </div>

            {/* GitHub connection */}
            <div className="rounded-2xl border border-white/[0.09] bg-[#090c11] p-5 sm:p-6">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div className="flex items-center gap-4">
                  <div className="flex h-12 w-12 items-center justify-center rounded-xl border border-white/10 bg-white/[0.05] text-2xl">
                    ◉
                  </div>
                  <div>
                    <h3 className="font-serif text-base font-semibold">
                      GitHub
                    </h3>
                    <p className="mt-1 text-xs text-[#8992a2]">
                      Repository access
                    </p>
                  </div>
                </div>

                <span
                  className={`rounded-full border px-3 py-1.5 text-[10px] ${
                    connected
                      ? "border-emerald-400/20 bg-emerald-400/[0.07] text-emerald-300"
                      : connecting
                      ? "border-amber-400/20 bg-amber-400/[0.07] text-amber-300"
                      : "border-amber-400/20 bg-amber-400/[0.07] text-amber-300"
                  }`}
                >
                  {connected
                    ? "Connected · Demo"
                    : connecting
                    ? "Connecting..."
                    : "Not connected"}
                </span>
              </div>

              <div className="mt-5 border-t border-white/[0.07] pt-5">
                <p className="text-sm leading-6 text-[#a0a7b5]">
                  Connect your GitHub account to browse repositories and
                  select the code you want AgentCloud to inspect.
                </p>

                {!connected ? (
                  <button
                    type="button"
                    onClick={connectGitHub}
                    disabled={connecting}
                    className="mt-4 inline-flex items-center gap-2 rounded-xl border border-white/10 bg-white/[0.04] px-4 py-2.5 font-serif text-xs text-[#c6ccda] transition hover:border-[#a5b4fc]/40 hover:bg-[#a5b4fc]/[0.06] disabled:opacity-50"
                  >
                    {connecting ? "Connecting..." : "↗ Connect GitHub"}
                  </button>
                ) : (
                  <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                    <span className="text-xs text-emerald-300">
                      ✓ GitHub account connected
                    </span>
                    <button
                      type="button"
                      onClick={disconnectGitHub}
                      className="text-xs text-[#929aaa] underline hover:text-white"
                    >
                      Disconnect
                    </button>
                  </div>
                )}

                {githubNotice && (
                  <p className="mt-3 rounded-lg border border-[#a5b4fc]/15 bg-[#a5b4fc]/[0.05] p-3 text-xs leading-5 text-[#b9c3ff]">
                    {githubNotice}
                  </p>
                )}
              </div>
            </div>

            {/* Repository mode */}
            <div className="mt-8">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="font-serif text-base font-semibold">
                    Repository structure
                  </h3>
                  <p className="mt-1 text-xs text-[#737d90]">
                    How is your code organized?
                  </p>
                </div>

                <div className="flex rounded-xl border border-white/[0.08] bg-[#090c11] p-1">
                  <button
                    type="button"
                    onClick={() => {
                      setRepoMode("single");
                      setBackendRepo("");
                      setSelectedBackend(null);
                    }}
                    className={`rounded-lg px-4 py-2 text-xs transition ${
                      repoMode === "single"
                        ? "bg-[#a5b4fc]/15 text-[#c5ccff]"
                        : "text-[#8992a2] hover:text-white"
                    }`}
                  >
                    Single repo
                  </button>
                  <button
                    type="button"
                    onClick={() => setRepoMode("split")}
                    className={`rounded-lg px-4 py-2 text-xs transition ${
                      repoMode === "split"
                        ? "bg-[#a5b4fc]/15 text-[#c5ccff]"
                        : "text-[#8992a2] hover:text-white"
                    }`}
                  >
                    Separate repos
                  </button>
                </div>
              </div>

              <div className="mb-5 flex gap-2">
                <button
                  type="button"
                  onClick={() => setRepoInputMode("browser")}
                  className={`rounded-lg border px-4 py-2 text-xs ${
                    repoInputMode === "browser"
                      ? "border-[#a5b4fc]/30 bg-[#a5b4fc]/10 text-[#c5ccff]"
                      : "border-white/10 text-[#8992a2]"
                  }`}
                >
                  Browse repositories
                </button>
                <button
                  type="button"
                  onClick={() => setRepoInputMode("manual")}
                  className={`rounded-lg border px-4 py-2 text-xs ${
                    repoInputMode === "manual"
                      ? "border-[#a5b4fc]/30 bg-[#a5b4fc]/10 text-[#c5ccff]"
                      : "border-white/10 text-[#8992a2]"
                  }`}
                >
                  Enter URL manually
                </button>
              </div>

              {repoInputMode === "browser" ? (
                connected ? (
                  <div className="space-y-5">
                    <RepositoryBrowser type="frontend" />
                    {repoMode === "split" && (
                      <RepositoryBrowser type="backend" />
                    )}
                  </div>
                ) : (
                  <div className="rounded-xl border border-dashed border-white/10 bg-[#090c11] p-8 text-center">
                    <p className="text-sm text-[#c3c9d8]">
                      Connect GitHub to browse repositories.
                    </p>
                    <p className="mt-2 text-xs text-[#737d90]">
                      Or switch to manual URL entry.
                    </p>
                  </div>
                )
              ) : (
                <div className="space-y-4">
                  <div>
                    <label className="font-serif text-sm text-[#dce0e9]">
                      {repoMode === "single"
                        ? "Project repository"
                        : "Frontend repository"}
                    </label>
                    <input
                      type="url"
                      value={frontendRepo}
                      onChange={(e) => {
                        setFrontendRepo(e.target.value);
                        setSelectedFrontend(null);
                      }}
                      placeholder="https://github.com/username/repository"
                      required
                      className={inputClass}
                    />
                    <label className="mt-3 block font-serif text-xs text-[#c3c9d8]">
                      Branch
                    </label>
                    <input
                      value={frontendBranch}
                      onChange={(e) => setFrontendBranch(e.target.value)}
                      className={inputClass}
                      placeholder="main"
                    />
                  </div>

                  {repoMode === "split" && (
                    <div>
                      <label className="font-serif text-sm text-[#dce0e9]">
                        Backend repository
                      </label>
                      <input
                        type="url"
                        value={backendRepo}
                        onChange={(e) => {
                          setBackendRepo(e.target.value);
                          setSelectedBackend(null);
                        }}
                        placeholder="https://github.com/username/backend"
                        required
                        className={inputClass}
                      />
                      <label className="mt-3 block font-serif text-xs text-[#c3c9d8]">
                        Branch
                      </label>
                      <input
                        value={backendBranch}
                        onChange={(e) => setBackendBranch(e.target.value)}
                        className={inputClass}
                        placeholder="main"
                      />
                    </div>
                  )}
                </div>
              )}

              {/* Selected source preview */}
              <div className="mt-5 rounded-xl border border-white/[0.07] bg-white/[0.02] p-4">
                <div className="mb-3 flex items-center justify-between">
                  <span className="font-mono text-[10px] tracking-[0.15em] text-[#899bff]">
                    SELECTED SOURCE
                  </span>
                  <span className="text-[10px] text-[#737d90]">
                    {selectedRepositories.length} added
                  </span>
                </div>

                {selectedRepositories.length > 0 ? (
                  <div className="space-y-2">
                    {selectedRepositories.map((repo, index) => (
                      <div
                        key={`${repo}-${index}`}
                        className="flex items-center gap-3 rounded-lg bg-white/[0.035] p-3"
                      >
                        <span className="text-sm text-[#a5b4fc]">◈</span>
                        <span className="min-w-0 flex-1 truncate text-xs text-[#b7bfce]">
                          {repo}
                        </span>
                        <span className="text-[10px] text-emerald-300">
                          Added
                        </span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-[#626b7b]">
                    Your repository details will appear here.
                  </p>
                )}
              </div>
            </div>

            {error && (
              <div className="mt-6 rounded-xl border border-rose-400/20 bg-rose-400/[0.07] px-4 py-3 text-sm leading-6 text-rose-300">
                {error}
              </div>
            )}

            <div className="mt-10 flex flex-col-reverse gap-3 border-t border-white/[0.08] pt-7 sm:flex-row sm:items-center sm:justify-between">
              <Link
                href="/projects"
                className="rounded-full border border-white/10 px-6 py-3.5 text-center font-serif text-sm text-[#b4bbc9] transition hover:border-white/25 hover:text-white"
              >
                Cancel
              </Link>

              <button
                type="submit"
                disabled={saving}
                className="rounded-full bg-white px-7 py-3.5 font-serif text-sm font-semibold text-black transition hover:bg-[#dce3ff] disabled:cursor-not-allowed disabled:opacity-60"
              >
                {saving ? "Creating..." : "Create project ↗"}
              </button>
            </div>
          </form>

          <aside className="space-y-5">
            <div className="rounded-[22px] border border-white/[0.09] bg-[#0e1014]/90 p-6">
              <div className="flex items-center gap-3">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl border border-[#a5b4fc]/20 bg-[#a5b4fc]/[0.07] text-xl text-[#a5b4fc]">
                  ◈
                </span>
                <div>
                  <p className="font-serif text-sm font-semibold text-white">
                    Your workspace
                  </p>
                  <p className="mt-1 text-xs text-[#737d90]">
                    AgentCloud
                  </p>
                </div>
              </div>
              <div className="my-6 h-px bg-white/[0.08]" />
              <p className="font-serif text-sm leading-7 text-[#a0a7b5]">
                Keep your repositories, code analysis, AI-powered fixes and
                deployment workflow organized in one place.
              </p>
            </div>

            <div className="rounded-[22px] border border-white/[0.09] bg-[#0e1014]/90 p-6">
              <p className="font-mono text-[10px] tracking-[0.2em] text-[#899bff]">
                WHAT HAPPENS NEXT
              </p>
              <div className="mt-6 space-y-6">
                {[
                  ["01", "Create workspace", "Save your project details."],
                  ["02", "Connect repositories", "Add your GitHub source code."],
                  ["03", "Scan your code", "Inspect your application for issues."],
                  ["04", "Review AI fixes", "Review suggested improvements."],
                  ["05", "Deploy", "Deploy and monitor your application."],
                ].map(([number, title, subtitle]) => (
                  <div key={number} className="flex gap-4">
                    <span className="font-mono text-xs text-[#899bff]">
                      {number}
                    </span>
                    <div>
                      <p className="font-serif text-sm text-white">{title}</p>
                      <p className="mt-1 text-xs leading-5 text-[#737d90]">
                        {subtitle}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-[22px] border border-[#a5b4fc]/15 bg-[#a5b4fc]/[0.035] p-6">
              <p className="font-mono text-[10px] tracking-[0.18em] text-[#a5b4fc]">
                PRO TIP
              </p>
              <p className="mt-3 font-serif text-sm leading-7 text-[#a0a7b5]">
                Keep your repositories accessible to the account that will
                authorize AgentCloud. Private repository access requires
                appropriate GitHub permissions.
              </p>
            </div>
          </aside>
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
