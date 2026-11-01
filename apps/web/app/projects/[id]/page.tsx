
"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import Navbar from "@/components/layout/Navbar";
import type { Project } from "@/lib/projects";
import { getProjects } from "@/lib/projectStorage";

type Severity = "Critical" | "High" | "Medium" | "Low";
type RepositoryType = "frontend" | "backend";
type FilterType = "All" | Severity;

type ScanIssue = {
  id: number;
  title: string;
  severity: Severity;
  category: string;
  file: string;
  line: number;
  description: string;
  recommendation: string;
  code: string;
};

const filters: FilterType[] = [
  "All",
  "Critical",
  "High",
  "Medium",
  "Low",
];

const statusStyles: Record<Project["status"], string> = {
  Deployed: "border-emerald-400/20 bg-emerald-400/10 text-emerald-300",
  Processing: "border-amber-400/20 bg-amber-400/10 text-amber-300",
  Failed: "border-rose-400/20 bg-rose-400/10 text-rose-300",
};

const severityStyles: Record<Severity, string> = {
  Critical: "border-rose-400/20 bg-rose-400/10 text-rose-300",
  High: "border-orange-400/20 bg-orange-400/10 text-orange-300",
  Medium: "border-amber-400/20 bg-amber-400/10 text-amber-300",
  Low: "border-sky-400/20 bg-sky-400/10 text-sky-300",
};

// Frontend sample findings for interface preview.
const frontendIssues: ScanIssue[] = [
  {
    id: 1,
    title: "Potential exposed environment variable",
    severity: "Critical",
    category: "Security",
    file: "src/config/environment.ts",
    line: 18,
    description:
      "A configuration value appears to be directly defined in the source code. Hardcoded secrets can accidentally become publicly accessible.",
    recommendation:
      "Move sensitive values into environment variables and access them through a secure configuration layer. Rotate any credentials that may already have been exposed.",
    code: `const API_SECRET = "your-secret-key";`,
  },
  {
    id: 2,
    title: "Missing input validation",
    severity: "High",
    category: "Security",
    file: "src/api/user.ts",
    line: 42,
    description:
      "User-provided input may reach the API handler without sufficient validation.",
    recommendation:
      "Validate and sanitize incoming data using a schema validation library before processing the request.",
    code: `const userId = req.query.userId;
const user = await findUser(userId);`,
  },
  {
    id: 3,
    title: "Unoptimized image loading",
    severity: "Medium",
    category: "Performance",
    file: "src/components/Profile.tsx",
    line: 27,
    description:
      "A standard image element is used for an image that may benefit from optimized loading.",
    recommendation:
      "Consider using an image optimization component, responsive sizing, and lazy loading where appropriate.",
    code: `<img src={profile.avatar} alt="Profile" />`,
  },
  {
    id: 4,
    title: "Missing error handling",
    severity: "Medium",
    category: "Reliability",
    file: "src/services/project.ts",
    line: 64,
    description:
      "An asynchronous operation does not appear to handle possible request failures.",
    recommendation:
      "Add appropriate error handling and provide a useful fallback state when the operation fails.",
    code: `const projects = await fetchProjects();
return projects.json();`,
  },
  {
    id: 5,
    title: "Unused variable detected",
    severity: "Low",
    category: "Code Quality",
    file: "src/utils/helpers.ts",
    line: 12,
    description:
      "A variable appears to be declared but is not used in the current file.",
    recommendation:
      "Remove the unused declaration or use it if it is required for the intended functionality.",
    code: `const defaultTimeout = 5000;`,
  },
];

// Separate backend sample findings for interface preview.
const backendIssues: ScanIssue[] = [
  {
    id: 11,
    title: "Unprotected API endpoint",
    severity: "Critical",
    category: "Security",
    file: "app/routes/admin.py",
    line: 34,
    description:
      "An administrative endpoint appears to be accessible without an authentication check.",
    recommendation:
      "Add authentication and role-based authorization before allowing access to administrative operations.",
    code: `@router.get("/admin/users")
async def get_users():
    return await fetch_users()`,
  },
  {
    id: 12,
    title: "Potential SQL injection",
    severity: "High",
    category: "Security",
    file: "app/database/queries.py",
    line: 56,
    description:
      "A database query appears to use dynamically constructed input.",
    recommendation:
      "Use parameterized queries or your ORM's safe query-building methods.",
    code: `query = f"SELECT * FROM users WHERE id = {user_id}"`,
  },
  {
    id: 13,
    title: "Missing request timeout",
    severity: "Medium",
    category: "Reliability",
    file: "app/services/external_api.py",
    line: 22,
    description:
      "An external API request does not appear to define a timeout.",
    recommendation:
      "Configure reasonable connection and response timeouts to prevent requests from hanging indefinitely.",
    code: `response = await client.get(api_url)`,
  },
  {
    id: 14,
    title: "Insufficient logging",
    severity: "Low",
    category: "Code Quality",
    file: "app/utils/logger.py",
    line: 15,
    description:
      "The current implementation may not provide enough context when an operation fails.",
    recommendation:
      "Add structured logging with useful context while avoiding sensitive information.",
    code: `logger.error("Request failed")`,
  },
];

function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <p className="font-mono text-[10px] tracking-[0.22em] text-[#899bff]">
      {children}
    </p>
  );
}

function StatCard({
  label,
  value,
  description,
  color,
}: {
  label: string;
  value: number;
  description: string;
  color: string;
}) {
  return (
    <div className="rounded-2xl border border-white/[0.09] bg-[#0e1014] p-5">
      <p className="font-serif text-sm text-[#929aaa]">{label}</p>
      <p className={`mt-4 text-3xl font-semibold ${color}`}>{value}</p>
      <p className="mt-2 font-serif text-xs text-[#687182]">
        {description}
      </p>
    </div>
  );
}

function RepositoryCard({
  title,
  url,
}: {
  title: string;
  url: string;
}) {
  return (
    <div className="rounded-2xl border border-white/[0.09] bg-[#0e1014] p-5">
      <div className="flex items-center justify-between">
        <p className="font-serif text-base text-white">{title}</p>
        <span className="text-lg text-[#a5b4fc]">âŒ˜</span>
      </div>

      {url ? (
        <>
          <p className="mt-3 break-all text-xs leading-6 text-[#929aaa]">
            {url}
          </p>
          <a
            href={url}
            target="_blank"
            rel="noreferrer"
            className="mt-5 inline-flex items-center gap-2 text-xs text-[#a5b4fc] transition hover:text-white"
          >
            Open repository â†—
          </a>
        </>
      ) : (
        <p className="mt-3 text-sm text-[#737d90]">
          No repository added yet.
        </p>
      )}
    </div>
  );
}

function ProjectDetailsContent() {
  const params = useParams<{ id: string }>();

  const [project, setProject] = useState<Project | null>(null);
  const [loaded, setLoaded] = useState(false);

  const [activeRepository, setActiveRepository] =
    useState<RepositoryType>("frontend");

  const [activeFilter, setActiveFilter] =
    useState<FilterType>("All");

  const [searchQuery, setSearchQuery] = useState("");
  const [selectedIssue, setSelectedIssue] = useState<number | null>(null);

  const [isScanning, setIsScanning] = useState(false);
  const [scanCompleted, setScanCompleted] = useState(false);
  const [scanProgress, setScanProgress] = useState(0);
  const [scanMessage, setScanMessage] = useState(
    "Sample findings are displayed for interface preview."
  );
  const [lastScanned, setLastScanned] = useState<string | null>(null);

  useEffect(() => {
    const allProjects = getProjects();
    const found = allProjects.find((item) => item.id === params.id);

    setProject(found ?? null);
    setLoaded(true);
  }, [params.id]);

  const repositories = useMemo(
    () => [
      {
        id: "frontend" as const,
        title: "Frontend",
        url: project?.frontendRepo ?? "",
      },
      {
        id: "backend" as const,
        title: "Backend",
        url: project?.backendRepo ?? "",
      },
    ],
    [project]
  );

  const availableRepositories = repositories.filter(
    (repo) => repo.url.trim().length > 0
  );

  useEffect(() => {
    if (availableRepositories.length === 0) return;

    const activeExists = availableRepositories.some(
      (repo) => repo.id === activeRepository
    );

    if (!activeExists) {
      setActiveRepository(availableRepositories[0].id);
    }
  }, [availableRepositories, activeRepository]);

  const currentRepository = repositories.find(
    (repo) => repo.id === activeRepository
  ) ?? repositories[0];

  const currentIssues =
    activeRepository === "frontend"
      ? frontendIssues
      : backendIssues;

  const filteredIssues = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();

    return currentIssues.filter((issue) => {
      const matchesSeverity =
        activeFilter === "All" || issue.severity === activeFilter;

      const matchesSearch =
        !query ||
        issue.title.toLowerCase().includes(query) ||
        issue.file.toLowerCase().includes(query) ||
        issue.category.toLowerCase().includes(query) ||
        issue.description.toLowerCase().includes(query);

      return matchesSeverity && matchesSearch;
    });
  }, [currentIssues, activeFilter, searchQuery]);

  // Keep the selected issue valid when the repository or filters change.
  useEffect(() => {
    if (filteredIssues.length === 0) {
      setSelectedIssue(null);
      return;
    }

    const selectionExists = filteredIssues.some(
      (issue) => issue.id === selectedIssue
    );

    if (!selectionExists) {
      setSelectedIssue(filteredIssues[0].id);
    }
  }, [filteredIssues, selectedIssue]);

  const selectedIssueData = filteredIssues.find(
    (issue) => issue.id === selectedIssue
  );

  const issueCounts = useMemo(() => {
    return {
      Critical: currentIssues.filter(
        (issue) => issue.severity === "Critical"
      ).length,
      High: currentIssues.filter(
        (issue) => issue.severity === "High"
      ).length,
      Medium: currentIssues.filter(
        (issue) => issue.severity === "Medium"
      ).length,
      Low: currentIssues.filter(
        (issue) => issue.severity === "Low"
      ).length,
    };
  }, [currentIssues]);

  const startScan = () => {
    if (isScanning || !currentRepository.url) return;

    setIsScanning(true);
    setScanCompleted(false);
    setScanProgress(0);
    setScanMessage("Initializing repository inspection...");

    const messages = [
      "Connecting to repository...",
      "Inspecting source files...",
      "Analyzing security patterns...",
      "Checking code quality...",
      "Preparing scan results...",
    ];

    let progress = 0;
    let messageIndex = 0;

    const interval = window.setInterval(() => {
      progress = Math.min(progress + 20, 100);
      setScanProgress(progress);

      messageIndex = Math.min(
        Math.floor(progress / 20) - 1,
        messages.length - 1
      );

      setScanMessage(messages[messageIndex]);

      if (progress >= 100) {
        window.clearInterval(interval);
        setIsScanning(false);
        setScanCompleted(true);
        setLastScanned(new Date().toLocaleString());
        setScanMessage(
          "Preview scan completed. Displaying sample findings."
        );
      }
    }, 650);
  };

  const clearFilters = () => {
    setActiveFilter("All");
    setSearchQuery("");
  };

  const changeRepository = (repository: RepositoryType) => {
    setActiveRepository(repository);
    clearFilters();
  };

  const hasRepositories = availableRepositories.length > 0;

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#080a0d] text-white">
      <div className="pointer-events-none absolute -left-40 top-40 h-[450px] w-[450px] rounded-full bg-[#102b38]/20 blur-[140px]" />
      <div className="pointer-events-none absolute -right-20 top-[35%] h-[400px] w-[400px] rounded-full bg-[#26346c]/15 blur-[140px]" />

      <div className="relative z-10 mx-auto max-w-[1440px] px-6 pb-20 sm:px-10 lg:px-16">
        <Navbar />

        <div className="mt-7 flex items-center justify-between gap-4">
          <Link
            href="/projects"
            className="inline-flex items-center gap-2 font-serif text-sm text-[#c3c9d8] transition hover:text-white"
          >
            <span>â†</span>
            All projects
          </Link>

          {project && (
            <Link
              href={`/projects/${project.id}/settings`}
              className="rounded-full border border-white/10 px-5 py-2.5 font-serif text-sm text-white transition hover:border-[#a5b4fc]/50 hover:bg-white/[0.04]"
            >
              Settings <span className="ml-1 text-[#a5b4fc]">â†—</span>
            </Link>
          )}
        </div>

        {!loaded ? (
          <div className="mt-20 h-64 animate-pulse rounded-2xl border border-white/[0.08] bg-[#0e1014]" />
        ) : !project ? (
          <div className="flex min-h-[65vh] flex-col items-center justify-center text-center">
            <p className="font-mono text-xs tracking-[0.2em] text-[#899bff]">
              PROJECT NOT FOUND
            </p>

            <h1
              className="mt-6 text-2xl text-white sm:text-3xl"
              style={{ fontFamily: "'Press Start 2P', monospace" }}
            >
              LOST IN SPACE.
            </h1>

            <p className="mt-5 font-serif text-sm text-[#929aaa]">
              This project may have been removed or does not exist.
            </p>

            <Link
              href="/projects"
              className="mt-8 rounded-full bg-white px-6 py-3 font-serif text-sm font-semibold text-black transition hover:bg-[#dce3ff]"
            >
              Back to projects â†—
            </Link>
          </div>
        ) : (
          <>
            {/* Project header */}
            <section className="pb-10 pt-16 sm:pt-20">
              <div className="mb-7 inline-flex items-center gap-3 rounded-full border border-white/10 bg-white/[0.035] px-5 py-3 font-serif text-xs tracking-[0.16em] text-[#c3c9d8]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#a5b4fc]" />
                YOUR WORKSPACE
                <span className="text-[#525b70]">/</span>
                REPOSITORY SCANNER
              </div>

              <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
                <div className="max-w-3xl">
                  <h1
                    className="text-2xl font-bold uppercase leading-[1.8] text-white sm:text-3xl"
                    style={{ fontFamily: "'Press Start 2P', monospace" }}
                  >
                    {project.name}
                    <span className="text-[#a5b4fc]">.</span>
                  </h1>

                  <p className="mt-6 max-w-2xl font-serif text-base leading-8 text-[#a0a7b5]">
                    {project.description || "Your project workspace and repository analysis."}
                  </p>
                </div>

                <span
                  className={`inline-flex w-fit items-center gap-2 rounded-full border px-4 py-2.5 font-serif text-xs ${statusStyles[project.status]}`}
                >
                  <span>â—</span>
                  {project.status}
                </span>
              </div>
            </section>

            {/* Scanner status and action */}
            <section className="mb-8 rounded-[22px] border border-[#899bff]/20 bg-[#111522]/80 p-6 sm:p-8">
              <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
                <div className="max-w-2xl">
                  <div className="flex items-center gap-3">
                    <span className="flex h-10 w-10 items-center justify-center rounded-xl border border-[#899bff]/20 bg-[#899bff]/10 text-xl text-[#a5b4fc]">
                      âŒ•
                    </span>
                    <SectionLabel>CODEBASE ANALYSIS</SectionLabel>
                  </div>

                  <h2 className="mt-5 font-serif text-2xl font-semibold">
                    Repository inspection
                  </h2>

                  <p className="mt-2 font-serif text-sm leading-6 text-[#929aaa]">
                    Review potential security, performance, reliability, and
                    code quality issues across your connected repositories.
                  </p>

                  <p className="mt-3 font-serif text-xs text-[#8992a2]">
                    {scanMessage}
                  </p>

                  {lastScanned && (
                    <p className="mt-2 font-serif text-xs text-[#687182]">
                      Last scanned: {lastScanned}
                    </p>
                  )}
                </div>

                <div className="flex flex-col gap-3">
                  <button
                    onClick={startScan}
                    disabled={!hasRepositories || isScanning}
                    className="inline-flex min-w-[190px] items-center justify-center gap-3 rounded-full bg-white px-7 py-4 font-serif text-sm font-semibold text-black transition hover:bg-[#dce3ff] disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    {isScanning ? (
                      <>
                        <span className="h-4 w-4 animate-spin rounded-full border-2 border-black/30 border-t-black" />
                        Scanning...
                      </>
                    ) : scanCompleted ? (
                      "Rescan Repository â†»"
                    ) : (
                      "Scan Repository â†—"
                    )}
                  </button>

                  {!hasRepositories && (
                    <p className="max-w-[220px] text-center font-serif text-xs text-rose-300">
                      Connect a repository before starting a scan.
                    </p>
                  )}
                </div>
              </div>

              {isScanning && (
                <div className="mt-7">
                  <div className="mb-2 flex justify-between font-mono text-[10px] text-[#929aaa]">
                    <span>SCAN PROGRESS</span>
                    <span>{scanProgress}%</span>
                  </div>

                  <div className="h-2 overflow-hidden rounded-full bg-white/[0.08]">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-[#899bff] to-cyan-300 transition-all duration-500"
                      style={{ width: `${scanProgress}%` }}
                    />
                  </div>
                </div>
              )}

              <div className="mt-6 flex flex-wrap items-center gap-3">
                <span className="rounded-full border border-amber-400/20 bg-amber-400/[0.06] px-4 py-2 font-mono text-[10px] tracking-wider text-amber-300">
                  PREVIEW MODE
                </span>
                <span className="font-serif text-xs text-[#737d90]">
                  The scan interaction is simulated and uses sample findings.
                  Live repository scanning is not connected yet.
                </span>
              </div>
            </section>

            {/* Repository selection */}
            <section className="mb-12">
              <div className="mb-5">
                <SectionLabel>SOURCE CODE</SectionLabel>
                <h2 className="mt-3 font-serif text-2xl font-semibold">
                  Connected repositories
                </h2>
                <p className="mt-2 font-serif text-sm text-[#8992a2]">
                  Select a repository to inspect its codebase.
                </p>
              </div>

              <div className="grid gap-5 md:grid-cols-2">
                <RepositoryCard
                  title="Frontend repository"
                  url={project.frontendRepo}
                />
                <RepositoryCard
                  title="Backend repository"
                  url={project.backendRepo}
                />
              </div>

              {!hasRepositories && (
                <div className="mt-5 rounded-2xl border border-dashed border-white/15 bg-white/[0.02] p-8 text-center">
                  <p className="font-serif text-base font-medium text-white">
                    No repositories connected
                  </p>
                  <p className="mt-2 font-serif text-sm leading-6 text-[#8992a2]">
                    Add a GitHub repository to this project to begin codebase
                    inspection.
                  </p>
                  <Link
                    href={`/projects/${project.id}/settings`}
                    className="mt-5 inline-flex rounded-full border border-[#899bff]/30 px-5 py-3 font-serif text-xs text-[#c7ceff] transition hover:bg-[#899bff]/10"
                  >
                    Manage project settings â†—
                  </Link>
                </div>
              )}
            </section>

            {/* Findings overview */}
            {hasRepositories && (
              <>
                <section className="mb-12">
                  <div className="mb-5 flex items-end justify-between gap-4">
                    <div>
                      <SectionLabel>SCAN SUMMARY</SectionLabel>
                      <h2 className="mt-3 font-serif text-2xl font-semibold">
                        Findings overview
                      </h2>
                    </div>

                    <span className="font-mono text-[10px] text-[#687182]">
                      SAMPLE DATA
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
                    <StatCard
                      label="Critical issues"
                      value={issueCounts.Critical}
                      description="Immediate attention"
                      color="text-rose-300"
                    />
                    <StatCard
                      label="High severity"
                      value={issueCounts.High}
                      description="Needs prioritization"
                      color="text-orange-300"
                    />
                    <StatCard
                      label="Medium severity"
                      value={issueCounts.Medium}
                      description="Review recommended"
                      color="text-amber-300"
                    />
                    <StatCard
                      label="Low severity"
                      value={issueCounts.Low}
                      description="Quality improvements"
                      color="text-sky-300"
                    />
                  </div>
                </section>

                {/* Repository scanner */}
                <section className="mb-12">
                  <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
                    <div>
                      <SectionLabel>INSPECTION WORKSPACE</SectionLabel>
                      <h2 className="mt-3 font-serif text-2xl font-semibold">
                        Detected issues
                      </h2>
                      <p className="mt-2 font-serif text-sm text-[#8992a2]">
                        Browse findings, inspect affected files, and review
                        recommended actions.
                      </p>
                    </div>

                    <span className="w-fit rounded-full border border-white/10 bg-white/[0.035] px-4 py-2 font-serif text-xs text-[#929aaa]">
                      {currentIssues.length} sample findings
                    </span>
                  </div>

                  {/* Repository tabs */}
                  {availableRepositories.length > 1 && (
                    <div className="mb-5 flex flex-wrap gap-2">
                      {availableRepositories.map((repo) => (
                        <button
                          key={repo.id}
                          onClick={() => changeRepository(repo.id)}
                          className={`rounded-full border px-5 py-2.5 font-serif text-xs transition ${
                            activeRepository === repo.id
                              ? "border-[#a5b4fc]/40 bg-[#899bff]/10 text-[#c7ceff]"
                              : "border-white/10 bg-white/[0.025] text-[#8992a2] hover:border-white/20 hover:text-white"
                          }`}
                        >
                          {repo.title} repository
                        </button>
                      ))}
                    </div>
                  )}

                  <div className="overflow-hidden rounded-[22px] border border-white/[0.09] bg-[#0e1014]">
                    {/* Toolbar */}
                    <div className="flex flex-col gap-4 border-b border-white/[0.08] p-5 lg:flex-row lg:items-center lg:justify-between">
                      <div>
                        <p className="font-serif text-sm font-medium text-white">
                          {currentRepository.title} inspection
                        </p>
                        <p className="mt-1 break-all font-serif text-xs text-[#737d90]">
                          {currentRepository.url}
                        </p>
                      </div>

                      <div className="relative w-full lg:max-w-xs">
                        <span className="absolute left-4 top-1/2 -translate-y-1/2 text-[#737d90]">
                          âŒ•
                        </span>
                        <input
                          type="text"
                          value={searchQuery}
                          onChange={(event) =>
                            setSearchQuery(event.target.value)
                          }
                          placeholder="Search issues or files..."
                          className="w-full rounded-full border border-white/10 bg-[#080a0d] py-3 pl-10 pr-4 font-serif text-xs text-white outline-none transition placeholder:text-[#626c7e] focus:border-[#899bff]/50"
                        />
                      </div>
                    </div>

                    {/* Severity filters */}
                    <div className="flex flex-wrap gap-2 border-b border-white/[0.08] px-5 py-4">
                      {filters.map((filter) => (
                        <button
                          key={filter}
                          onClick={() => setActiveFilter(filter)}
                          className={`rounded-full px-4 py-2 font-serif text-xs transition ${
                            activeFilter === filter
                              ? "bg-white text-black"
                              : "border border-white/10 text-[#8992a2] hover:border-white/25 hover:text-white"
                          }`}
                        >
                          {filter}
                          {filter !== "All" && (
                            <span className="ml-2 opacity-70">
                              {issueCounts[filter]}
                            </span>
                          )}
                        </button>
                      ))}
                    </div>

                    {/* Issue list and details */}
                    <div className="grid lg:grid-cols-[0.95fr_1.05fr]">
                      <div className="border-b border-white/[0.08] lg:border-b-0 lg:border-r">
                        <div className="flex items-center justify-between px-5 py-4">
                          <p className="font-mono text-[10px] tracking-wider text-[#737d90]">
                            ISSUE LIST
                          </p>
                          <p className="font-serif text-xs text-[#737d90]">
                            {filteredIssues.length} results
                          </p>
                        </div>

                        <div className="max-h-[560px] overflow-y-auto">
                          {filteredIssues.length === 0 ? (
                            <div className="px-5 py-12 text-center">
                              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full border border-white/10 bg-white/[0.03] text-xl text-[#a5b4fc]">
                                âœ“
                              </div>
                              <p className="mt-4 font-serif text-sm font-medium text-white">
                                No matching issues found
                              </p>
                              <p className="mt-2 font-serif text-xs text-[#737d90]">
                                Try changing your filters or search query.
                              </p>
                              <button
                                onClick={clearFilters}
                                className="mt-4 font-serif text-xs text-[#a5b4fc] hover:text-white"
                              >
                                Clear filters
                              </button>
                            </div>
                          ) : (
                            filteredIssues.map((issue) => (
                              <button
                                key={issue.id}
                                onClick={() => setSelectedIssue(issue.id)}
                                className={`block w-full border-t border-white/[0.06] px-5 py-5 text-left transition hover:bg-white/[0.035] ${
                                  selectedIssue === issue.id
                                    ? "bg-[#899bff]/[0.07]"
                                    : ""
                                }`}
                              >
                                <div className="flex items-start justify-between gap-3">
                                  <div className="min-w-0">
                                    <p className="font-serif text-sm font-medium leading-6 text-white">
                                      {issue.title}
                                    </p>
                                    <p className="mt-2 break-all font-mono text-[10px] text-[#737d90]">
                                      {issue.file}:{issue.line}
                                    </p>
                                  </div>

                                  <span
                                    className={`shrink-0 rounded-full border px-3 py-1.5 font-serif text-[10px] ${severityStyles[issue.severity]}`}
                                  >
                                    {issue.severity}
                                  </span>
                                </div>

                                <div className="mt-4 flex items-center justify-between gap-3">
                                  <span className="font-serif text-[10px] text-[#8992a2]">
                                    {issue.category}
                                  </span>
                                  <span className="font-serif text-xs text-[#a5b4fc]">
                                    View details â†’
                                  </span>
                                </div>
                              </button>
                            ))
                          )}
                        </div>
                      </div>

                      {/* Issue details */}
                      <div className="min-h-[400px] p-5 sm:p-7">
                        {selectedIssueData ? (
                          <>
                            <div className="flex flex-wrap items-center justify-between gap-3">
                              <SectionLabel>ISSUE DETAILS</SectionLabel>
                              <span
                                className={`rounded-full border px-3 py-1.5 font-serif text-[10px] ${severityStyles[selectedIssueData.severity]}`}
                              >
                                {selectedIssueData.severity} severity
                              </span>
                            </div>

                            <h3 className="mt-5 font-serif text-xl font-semibold leading-8 text-white">
                              {selectedIssueData.title}
                            </h3>

                            <div className="mt-4 flex flex-wrap gap-2">
                              <span className="rounded-full border border-white/10 px-3 py-1.5 font-serif text-[10px] text-[#929aaa]">
                                {selectedIssueData.category}
                              </span>
                              <span className="rounded-full border border-white/10 px-3 py-1.5 font-serif text-[10px] text-[#929aaa]">
                                Line {selectedIssueData.line}
                              </span>
                            </div>

                            <div className="mt-7">
                              <p className="font-mono text-[10px] tracking-wider text-[#899bff]">
                                AFFECTED FILE
                              </p>
                              <p className="mt-3 break-all font-mono text-xs text-[#c3c9d8]">
                                {selectedIssueData.file}
                              </p>
                            </div>

                            <div className="mt-7">
                              <p className="font-mono text-[10px] tracking-wider text-[#899bff]">
                                DESCRIPTION
                              </p>
                              <p className="mt-3 font-serif text-sm leading-7 text-[#a0a7b5]">
                                {selectedIssueData.description}
                              </p>
                            </div>

                            <div className="mt-7">
                              <p className="font-mono text-[10px] tracking-wider text-[#899bff]">
                                CODE REFERENCE
                              </p>
                              <pre className="mt-3 overflow-x-auto rounded-xl border border-white/[0.08] bg-[#080a0d] p-4 font-mono text-xs leading-7 text-[#c3c9d8]">
                                <code>{selectedIssueData.code}</code>
                              </pre>
                            </div>

                            <div className="mt-7 rounded-xl border border-[#899bff]/15 bg-[#899bff]/[0.05] p-5">
                              <p className="font-mono text-[10px] tracking-wider text-[#a5b4fc]">
                                SUGGESTED REMEDIATION
                              </p>
                              <p className="mt-3 font-serif text-sm leading-7 text-[#b4bbca]">
                                {selectedIssueData.recommendation}
                              </p>
                            </div>

                            <Link
                              href={`/projects/${project.id}/fixes`}
                              className="mt-6 inline-flex items-center gap-2 font-serif text-xs text-[#a5b4fc] transition hover:text-white"
                            >
                              Explore AI fixes for this issue â†’
                            </Link>
                          </>
                        ) : (
                          <div className="flex min-h-[350px] items-center justify-center text-center">
                            <div>
                              <p className="font-serif text-sm text-[#929aaa]">
                                Select an issue to inspect its details.
                              </p>
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                </section>
              </>
            )}

            {/* AI fixes next step */}
            <section className="rounded-[22px] border border-[#899bff]/20 bg-gradient-to-br from-[#111522] to-[#0e1014] p-6 sm:p-8">
              <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
                <div className="max-w-2xl">
                  <SectionLabel>NEXT STEP</SectionLabel>
                  <h2 className="mt-3 font-serif text-2xl font-semibold">
                    Ready to fix your codebase?
                  </h2>
                  <p className="mt-3 font-serif text-sm leading-7 text-[#929aaa]">
                    Review suggested fixes, understand the proposed changes,
                    and prepare your codebase for the deployment workflow.
                  </p>
                  <p className="mt-3 font-serif text-xs text-[#687182]">
                    AI-powered fixes will become available after backend
                    integration.
                  </p>
                </div>

                <Link
                  href={`/projects/${project.id}/fixes`}
                  className="inline-flex w-fit shrink-0 items-center gap-3 rounded-full bg-white px-7 py-4 font-serif text-sm font-semibold text-black transition hover:bg-[#dce3ff]"
                >
                  Explore AI fixes
                  <span>â†—</span>
                </Link>
              </div>
            </section>
          </>
        )}

        <footer className="mt-16 border-t border-white/[0.08] pt-6">
          <p className="font-serif text-xs text-[#687182]">
            AgentCloud â€” Build. Analyze. Deploy. All in one place.
          </p>
        </footer>
      </div>
    </main>
  );
}

export default function ProjectDetailsPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen flex items-center justify-center bg-[#080b14] text-white">
          Loading project...
        </div>
      }
    >
      <ProjectDetailsContent />
    </Suspense>
  );
}
