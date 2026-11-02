
"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import Navbar from "@/components/layout/Navbar";
import {
  projects as defaultProjects,
  type Project,
} from "@/lib/projects";
import {
  getProjects,
  initializeProjects,
} from "@/lib/projectStorage";

const statusStyles: Record<Project["status"], string> = {
  Deployed: "border-emerald-400/20 bg-emerald-400/10 text-emerald-300",
  Processing: "border-amber-400/20 bg-amber-400/10 text-amber-300",
  Failed: "border-rose-400/20 bg-rose-400/10 text-rose-300",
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
    <div className="flex flex-col items-center">
      <div className="relative w-full max-w-[270px]">
        <svg
          viewBox="0 0 200 120"
          className="w-full overflow-visible"
          role="img"
          aria-label={`${label}: ${progress}%`}
        >
          <defs>
            <linearGradient id="dashboardGauge" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#6478ff" />
              <stop offset="100%" stopColor="#b0baff" />
            </linearGradient>
            <filter id="dashboardGlow">
              <feGaussianBlur stdDeviation="3" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          <path
            d="M 18 100 A 82 82 0 0 1 182 100"
            fill="none"
            stroke="#292e3b"
            strokeWidth="13"
            strokeLinecap="round"
          />

          <path
            d="M 18 100 A 82 82 0 0 1 182 100"
            fill="none"
            stroke="url(#dashboardGauge)"
            strokeWidth="13"
            strokeLinecap="round"
            pathLength="100"
            strokeDasharray="100"
            strokeDashoffset={100 - progress}
            filter="url(#dashboardGlow)"
            className="transition-all duration-1000 ease-out"
          />
        </svg>

        <div className="absolute inset-x-0 bottom-0 flex flex-col items-center">
          <span className="text-4xl font-semibold tracking-tight text-white">
            {progress}%
          </span>
          <span className="mt-1 text-[10px] uppercase tracking-[0.2em] text-[#8992a5]">
            {label}
          </span>
        </div>
      </div>

      <p className="mt-5 text-center font-serif text-sm text-[#929aaa]">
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
  icon: string;
}) {
  return (
    <div className="group relative overflow-hidden rounded-2xl border border-white/[0.08] bg-[#101319] p-5 transition-all duration-300 hover:-translate-y-1 hover:border-white/[0.17] sm:p-6">
      <div className="absolute -right-8 -top-8 h-28 w-28 rounded-full bg-[#7184ff]/[0.06] blur-3xl transition group-hover:bg-[#7184ff]/[0.12]" />

      <div className="relative flex items-center justify-between">
        <span className="font-serif text-sm text-[#929aaa]">{label}</span>
        <span className={`text-xl ${accent}`}>{icon}</span>
      </div>

      <div className={`relative mt-5 text-3xl font-semibold ${accent}`}>
        {value}
      </div>

      <p className="relative mt-2 text-[11px] text-[#697386]">
        {description}
      </p>
    </div>
  );
}

function ProjectCard({ project }: { project: Project }) {
  return (
    <Link
      href={`/projects/${project.id}`}
      className="group relative flex min-h-[230px] flex-col overflow-hidden rounded-2xl border border-white/[0.09] bg-[#101319] p-5 transition-all duration-300 hover:-translate-y-1 hover:border-[#899bff]/40 hover:bg-[#141821] sm:p-6"
    >
      <div className="pointer-events-none absolute -right-16 -top-16 h-44 w-44 rounded-full bg-[#6479ff]/[0.07] blur-3xl transition-all duration-500 group-hover:bg-[#6479ff]/[0.15]" />

      <div className="relative flex items-center justify-between">
        <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-white/10 bg-white/[0.04] text-xl text-[#a5b4fc]">
          ◈
        </div>

        <span
          className={`rounded-full border px-3 py-1.5 text-[10px] tracking-wide ${statusStyles[project.status]}`}
        >
          <span className="mr-2">●</span>
          {project.status}
        </span>
      </div>

      <div className="relative mt-6">
        <h3 className="font-serif text-lg font-semibold text-white transition-colors group-hover:text-[#a5b4fc]">
          {project.name}
        </h3>

        <p className="mt-2 line-clamp-2 text-sm leading-6 text-[#9299a9]">
          {project.description || "Your AgentCloud project"}
        </p>
      </div>

      <div className="relative mt-auto flex items-center justify-between border-t border-white/[0.08] pt-4 mt-5">
        <span className="text-[11px] text-[#717989]">
          Updated {project.updated}
        </span>

        <span className="flex items-center gap-2 text-xs text-[#a5b4fc] transition-all group-hover:gap-3">
          Open project <span>↗</span>
        </span>
      </div>
    </Link>
  );
}

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    initializeProjects(defaultProjects);
    setProjects(getProjects());
    setLoaded(true);
  }, []);

  const stats = useMemo(() => {
    const total = projects.length;
    const deployed = projects.filter(
      (p) => p.status === "Deployed"
    ).length;
    const processing = projects.filter(
      (p) => p.status === "Processing"
    ).length;
    const failed = projects.filter(
      (p) => p.status === "Failed"
    ).length;

    return {
      total,
      deployed,
      processing,
      failed,
      deploymentRate:
        total > 0 ? Math.round((deployed / total) * 100) : 0,
    };
  }, [projects]);

  const recentProjects = useMemo(
    () => projects.slice(0, 3),
    [projects]
  );

  const healthItems = [
    {
      label: "Successfully deployed",
      count: stats.deployed,
      color: "bg-emerald-400",
      textColor: "text-emerald-300",
    },
    {
      label: "Currently processing",
      count: stats.processing,
      color: "bg-amber-400",
      textColor: "text-amber-300",
    },
    {
      label: "Needs attention",
      count: stats.failed,
      color: "bg-rose-400",
      textColor: "text-rose-300",
    },
  ];

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#080a0d] text-white">
      {/* Ambient background */}
      <div className="pointer-events-none absolute -left-40 top-40 h-[500px] w-[500px] rounded-full bg-[#263b70]/15 blur-[140px]" />
      <div className="pointer-events-none absolute right-0 top-[35%] h-[450px] w-[450px] rounded-full bg-[#45317b]/10 blur-[150px]" />

      <div className="relative z-10 mx-auto max-w-[1440px] px-5 pb-20 sm:px-8 lg:px-14">
        <Navbar />

        {/* Welcome section */}
        <section className="flex flex-col justify-between gap-8 pb-12 pt-16 sm:pt-20 lg:flex-row lg:items-end lg:pt-24">
          <div className="max-w-3xl">
            <div className="mb-7 inline-flex items-center gap-3 rounded-full border border-white/10 bg-white/[0.035] px-5 py-3 font-serif text-xs tracking-[0.16em] text-[#c3c9d8]">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 shadow-[0_0_10px_#34d399]" />
              YOUR CONTROL CENTRE
            </div>

            <h1
              className="text-xl font-bold uppercase leading-[2] tracking-normal text-white sm:text-2xl lg:text-3xl"
              style={{ fontFamily: "'Press Start 2P', monospace" }}
            >
              YOUR DASHBOARD
              <br />
              <span className="text-[#a5b4fc]">AT A GLANCE.</span>
            </h1>

            <p className="mt-7 max-w-2xl font-serif text-base leading-8 text-[#a0a7b5] sm:text-lg">
              Your projects, deployments and development activity.
              Everything you need to keep building, in one place.
            </p>
          </div>

          <Link
            href="/projects/new"
            className="inline-flex w-fit shrink-0 items-center gap-3 rounded-2xl bg-white px-7 py-4 font-serif text-sm font-semibold text-black transition hover:-translate-y-0.5 hover:bg-[#dce3ff]"
          >
            + New project <span className="text-lg">↗</span>
          </Link>
        </section>

        {/* Statistics */}
        <section className="grid grid-cols-2 gap-3 lg:grid-cols-4 lg:gap-4">
          <StatCard
            label="Total projects"
            value={loaded ? stats.total : "—"}
            description="Projects in your workspace"
            accent="text-[#a5b4fc]"
            icon="◈"
          />

          <StatCard
            label="Deployed"
            value={loaded ? stats.deployed : "—"}
            description="Successfully deployed projects"
            accent="text-emerald-300"
            icon="↗"
          />

          <StatCard
            label="In progress"
            value={loaded ? stats.processing : "—"}
            description="Projects being processed"
            accent="text-amber-300"
            icon="◷"
          />

          <StatCard
            label="Failed"
            value={loaded ? stats.failed : "—"}
            description="Projects needing attention"
            accent="text-rose-300"
            icon="!"
          />
        </section>

        {/* Analytics */}
        <section className="mt-7 grid gap-5 lg:grid-cols-[1.15fr_0.85fr]">
          {/* Deployment overview */}
          <div className="relative overflow-hidden rounded-2xl border border-white/[0.09] bg-[#101319]/90 p-6 sm:p-8">
            <div className="absolute -right-20 -top-24 h-64 w-64 rounded-full bg-[#6479ff]/[0.08] blur-[80px]" />

            <div className="relative">
              <p className="font-mono text-[10px] tracking-[0.2em] text-[#899bff]">
                DEPLOYMENT ANALYTICS
              </p>

              <h2 className="mt-2 font-serif text-xl font-semibold text-white">
                Deployment overview
              </h2>

              <div className="mt-8 grid items-center gap-6 sm:grid-cols-[1fr_1fr]">
                <SemiCircleGauge
                  value={loaded ? stats.deploymentRate : 0}
                  label="Deployed"
                  detail={
                    stats.total > 0
                      ? `${stats.deployed} out of ${stats.total} projects deployed`
                      : "Create a project to see your progress"
                  }
                />

                <div className="space-y-6">
                  {healthItems.map((item) => (
                    <div key={item.label}>
                      <div className="mb-2 flex items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className={`h-2 w-2 rounded-full ${item.color}`} />
                          <span className="font-serif text-sm text-[#aab1c0]">
                            {item.label}
                          </span>
                        </div>

                        <span className={`text-sm font-semibold ${item.textColor}`}>
                          {loaded ? item.count : "—"}
                        </span>
                      </div>

                      <div className="h-1.5 overflow-hidden rounded-full bg-white/[0.07]">
                        <div
                          className={`h-full rounded-full ${item.color} transition-all duration-700`}
                          style={{
                            width: `${
                              stats.total > 0
                                ? (item.count / stats.total) * 100
                                : 0
                            }%`,
                          }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="mt-8 border-t border-white/[0.07] pt-5">
                <p className="text-xs leading-6 text-[#737d90]">
                  Deployment rate represents the percentage of projects
                  currently marked as deployed.
                </p>
              </div>
            </div>
          </div>

          {/* Quick actions */}
          <div className="rounded-2xl border border-white/[0.09] bg-[#101319]/90 p-6 sm:p-8">
            <p className="font-mono text-[10px] tracking-[0.2em] text-[#899bff]">
              QUICK ACCESS
            </p>

            <h2 className="mt-2 font-serif text-xl font-semibold text-white">
              What&apos;s next?
            </h2>

            <p className="mt-2 font-serif text-sm leading-6 text-[#929aaa]">
              Jump straight into your next development task.
            </p>

            <div className="mt-7 space-y-3">
              <Link
                href="/projects/new"
                className="group flex items-center gap-4 rounded-xl border border-white/[0.08] bg-white/[0.025] p-4 transition hover:border-[#a5b4fc]/30 hover:bg-[#a5b4fc]/[0.05]"
              >
                <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#a5b4fc]/10 text-xl text-[#a5b4fc]">
                  +
                </span>

                <span className="min-w-0 flex-1">
                  <span className="block font-serif text-sm font-semibold text-white">
                    Create a project
                  </span>
                  <span className="mt-1 block text-xs text-[#737d90]">
                    Start with a new repository
                  </span>
                </span>

                <span className="text-[#737d90] transition group-hover:translate-x-1 group-hover:text-[#a5b4fc]">
                  →
                </span>
              </Link>

              <Link
                href="/about"
                className="group flex items-center gap-4 rounded-xl border border-white/[0.08] bg-white/[0.025] p-4 transition hover:border-[#a5b4fc]/30 hover:bg-[#a5b4fc]/[0.05]"
              >
                <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#a5b4fc]/10 text-xl text-[#a5b4fc]">
                  ✳
                </span>

                <span className="min-w-0 flex-1">
                  <span className="block font-serif text-sm font-semibold text-white">
                    Explore AgentCloud
                  </span>
                  <span className="mt-1 block text-xs text-[#737d90]">
                    Learn about the platform
                  </span>
                </span>

                <span className="text-[#737d90] transition group-hover:translate-x-1 group-hover:text-[#a5b4fc]">
                  →
                </span>
              </Link>
            </div>
          </div>
        </section>

        {/* Recent projects */}
        <section className="mt-12">
          <div className="mb-6 flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
            <div>
              <p className="font-mono text-[10px] tracking-[0.2em] text-[#899bff]">
                YOUR WORKSPACE
              </p>

              <h2 className="mt-2 font-serif text-2xl font-semibold text-white">
                Recent projects<span className="text-[#a5b4fc]">.</span>
              </h2>

              <p className="mt-2 font-serif text-sm text-[#8992a2]">
                Pick up where you left off.
              </p>
            </div>

            <span className="w-fit rounded-full border border-white/10 bg-white/[0.035] px-4 py-2 font-serif text-xs text-[#aab2c1]">
              {loaded ? `${projects.length} projects` : "Loading..."}
            </span>
          </div>

          {!loaded ? (
            <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
              {[1, 2, 3].map((item) => (
                <div
                  key={item}
                  className="h-[230px] animate-pulse rounded-2xl border border-white/[0.07] bg-[#101319]"
                />
              ))}
            </div>
          ) : recentProjects.length > 0 ? (
            <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
              {recentProjects.map((project) => (
                <ProjectCard key={project.id} project={project} />
              ))}
            </div>
          ) : (
            <div className="flex min-h-[300px] flex-col items-center justify-center rounded-2xl border border-dashed border-white/15 bg-[#101319]/80 px-6 text-center">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-[#a5b4fc]/20 bg-[#a5b4fc]/[0.06] text-2xl text-[#a5b4fc]">
                ◈
              </div>

              <h3 className="mt-6 font-serif text-xl text-white">
                Your workspace is waiting.
              </h3>

              <p className="mt-3 max-w-sm font-serif text-sm leading-6 text-[#929aaa]">
                Create your first project and it will appear here.
              </p>

              <Link
                href="/projects/new"
                className="mt-6 rounded-full bg-white px-6 py-3 font-serif text-sm font-semibold text-black transition hover:bg-[#dce3ff]"
              >
                Start building ↗
              </Link>
            </div>
          )}
        </section>

        {/* Workflow banner */}
        <section className="relative mt-12 overflow-hidden rounded-2xl border border-[#a5b4fc]/15 bg-gradient-to-r from-[#171b2c] via-[#111521] to-[#101319] p-7 sm:p-9">
          <div className="pointer-events-none absolute -right-10 -top-28 h-72 w-72 rounded-full bg-[#7587ff]/10 blur-[90px]" />

          <div className="relative flex flex-col justify-between gap-6 sm:flex-row sm:items-center">
            <div>
              <p className="font-mono text-[10px] tracking-[0.2em] text-[#a5b4fc]">
                THE AGENTCLOUD WORKFLOW
              </p>

              <h2 className="mt-3 font-serif text-xl font-semibold text-white sm:text-2xl">
                Build. Analyze. Deploy.
              </h2>

              <p className="mt-2 max-w-xl font-serif text-sm leading-6 text-[#929aaa]">
                Bring your repositories into one workspace and take your
                projects from code to deployment.
              </p>
            </div>

            <Link
              href="/projects/new"
              className="inline-flex w-fit shrink-0 items-center gap-3 rounded-xl bg-white px-6 py-3.5 font-serif text-sm font-semibold text-black transition hover:-translate-y-0.5 hover:bg-[#dce3ff]"
            >
              Get started <span>↗</span>
            </Link>
          </div>
        </section>

        {/* Footer */}
        <footer className="mt-16 flex flex-col justify-between gap-3 border-t border-white/[0.08] pt-6 sm:flex-row">
          <Link
            href="/"
            className="font-serif text-xl font-bold tracking-tight text-white"
          >
            Agent<span className="text-[#a5b4fc]">Cloud</span>
          </Link>

          <p className="font-serif text-xs text-[#687182]">
            Build. Analyze. Deploy. All in one place.
          </p>
        </footer>
      </div>
    </main>
  );
}
