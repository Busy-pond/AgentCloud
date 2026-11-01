
"use client";

import Link from "next/link";
import Navbar from "@/components/layout/Navbar";

const features = [
  {
    number: "01",
    icon: "⌘",
    title: "Repository Intelligence",
    description: "Analyze your codebase and discover actionable insights.",
  },
  {
    number: "02",
    icon: "✳",
    title: "AI-Powered Fixes",
    description: "Review intelligent suggestions to improve your code.",
  },
  {
    number: "03",
    icon: "⬡",
    title: "Sandbox Testing",
    description: "Test applications in an isolated environment.",
  },
  {
    number: "04",
    icon: "↗",
    title: "Deployment Insights",
    description: "Track deployments, inspect logs, and monitor status.",
  },
];

const activities = [
  { label: "Repository connected", time: "2m ago", color: "bg-emerald-400" },
  { label: "Analysis completed", time: "4m ago", color: "bg-indigo-400" },
  { label: "3 issues identified", time: "6m ago", color: "bg-rose-400" },
  { label: "AI fixes generated", time: "8m ago", color: "bg-amber-300" },
];

export default function HomePage() {
  return (
    <main className="relative min-h-screen overflow-hidden bg-[#090a0d] text-white">
      {/* Background glow */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute left-1/2 top-0 h-[400px] w-[600px] -translate-x-1/2 rounded-full bg-cyan-500/[0.06] blur-[100px]" />
      </div>

      <div className="relative z-10">
        {/* Shared Navbar */}
        <div className="mx-auto max-w-[1440px] px-6 sm:px-10 lg:px-16">
          <Navbar />
        </div>

        {/* Hero */}
        <section className="mx-auto grid max-w-7xl items-center gap-14 px-6 pb-20 pt-20 sm:px-10 lg:grid-cols-2 lg:gap-12 lg:px-12 lg:pb-28 lg:pt-24">
          <div>
            <div className="mb-7 inline-flex items-center gap-3 rounded-full border border-white/10 bg-white/[0.035] px-4 py-2 font-mono text-[10px] uppercase tracking-[0.16em] text-gray-300 sm:text-xs">
              <span className="h-1.5 w-1.5 rounded-sm bg-indigo-300" />
              Build <span className="text-gray-600">/</span> Analyze{" "}
              <span className="text-gray-600">/</span> Deploy
            </div>

            <h1 className="font-pixel max-w-2xl text-[20px] leading-[1.9] tracking-normal sm:text-[25px] lg:text-[27px]">
              FROM CODEBASE
              <br />
              TO <span className="text-indigo-300">DEPLOYMENT.</span>
              <br />
              ALL IN ONE PLACE.
            </h1>

            <p className="mt-7 max-w-xl text-base leading-8 text-gray-400 sm:text-lg">
              Connect your GitHub repository, analyze your code, explore
              AI-powered fixes, and manage deployments from one workspace.
            </p>

            <div className="mt-9 flex flex-wrap gap-4">
              <Link
                href="/login"
                className="group inline-flex items-center gap-4 rounded-xl bg-white px-6 py-4 text-sm font-semibold text-black transition hover:-translate-y-0.5 hover:bg-gray-200"
              >
                Start building
                <span className="transition group-hover:translate-x-1">→</span>
              </Link>

              <a
                href="#workflow"
                className="inline-flex items-center gap-3 rounded-xl border border-white/15 bg-white/[0.025] px-6 py-4 text-sm text-gray-200 transition hover:bg-white/[0.06]"
              >
                <span className="text-indigo-300">▷</span>
                Explore workflow
              </a>
            </div>

            <div className="mt-9 flex flex-wrap gap-x-6 gap-y-3 text-xs text-gray-400 sm:text-sm">
              <span><span className="mr-2 text-indigo-300">✓</span>Code analysis</span>
              <span><span className="mr-2 text-indigo-300">✓</span>AI-assisted fixes</span>
              <span><span className="mr-2 text-indigo-300">✓</span>Deployment monitoring</span>
            </div>
          </div>

          {/* Dashboard preview */}
          <div className="relative mx-auto w-full max-w-2xl">
            <div className="absolute -inset-8 -z-10 rounded-full bg-indigo-400/[0.06] blur-3xl" />

            <div className="overflow-hidden rounded-2xl border border-white/[0.12] bg-[#0d0f14]/90 shadow-2xl backdrop-blur-2xl">
              <div className="flex items-center justify-between border-b border-white/[0.08] px-5 py-4">
                <div className="flex gap-2">
                  <span className="h-2.5 w-2.5 rounded-full bg-rose-400/80" />
                  <span className="h-2.5 w-2.5 rounded-full bg-amber-300/80" />
                  <span className="h-2.5 w-2.5 rounded-full bg-emerald-300/80" />
                </div>
                <span className="font-mono text-[10px] tracking-wider text-gray-500">
                  AGENTCLOUD / WORKSPACE
                </span>
                <span className="h-2 w-2 rounded-full bg-emerald-300" />
              </div>

              <div className="grid grid-cols-[110px_minmax(0,1fr)] sm:grid-cols-[145px_minmax(0,1fr)]">
                <aside className="border-r border-white/[0.07] p-3 sm:p-4">
                  <div className="mb-6 flex items-center gap-2 px-1">
                    <span className="text-lg text-indigo-300">◈</span>
                    <span className="text-xs font-semibold">Workspace</span>
                  </div>

                  <div className="space-y-2">
                    {[
                      ["▦", "Overview", true],
                      ["⌘", "Repositories", false],
                      ["⌕", "Analysis", false],
                      ["✳", "AI Fixes", false],
                      ["↗", "Deployments", false],
                      ["⚙", "Settings", false],
                    ].map(([icon, label, active]) => (
                      <div
                        key={String(label)}
                        className={`flex items-center gap-2 rounded-lg px-2 py-2 text-[9px] sm:text-[11px] ${
                          active
                            ? "border border-white/[0.07] bg-white/[0.07] text-white"
                            : "text-gray-500"
                        }`}
                      >
                        <span>{String(icon)}</span>
                        <span>{String(label)}</span>
                      </div>
                    ))}
                  </div>
                </aside>

                <div className="min-w-0 p-3 sm:p-5">
                  <div className="flex items-center justify-between gap-2">
                    <div>
                      <h2 className="text-sm font-semibold sm:text-base">Workspace</h2>
                      <p className="mt-1 text-[10px] text-gray-500">demo-project</p>
                    </div>
                    <span className="rounded-full border border-emerald-300/15 bg-emerald-300/[0.07] px-2 py-1 text-[9px] text-emerald-300">
                      ● Connected
                    </span>
                  </div>

                  <div className="mt-5 grid grid-cols-2 gap-2 sm:grid-cols-4">
                    {[
                      ["Issues", "12", "text-rose-300"],
                      ["Fixed", "8", "text-emerald-300"],
                      ["Deployments", "3", "text-indigo-300"],
                      ["Status", "Ready", "text-emerald-300"],
                    ].map(([label, value, color]) => (
                      <div
                        key={label}
                        className="min-w-0 rounded-xl border border-white/[0.08] bg-white/[0.02] p-3"
                      >
                        <p className="truncate text-[10px] text-gray-500">{label}</p>
                        <p className={`mt-2 truncate text-lg font-semibold ${color}`}>
                          {value}
                        </p>
                      </div>
                    ))}
                  </div>

                  <div className="mt-3 grid gap-3 sm:grid-cols-2">
                    <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-3 sm:p-4">
                      <h3 className="text-xs font-semibold">Analysis progress</h3>
                      <div className="mt-4 space-y-4">
                        {[
                          ["Repository connected", "✓", "text-emerald-300"],
                          ["Analyzing codebase", "✓", "text-emerald-300"],
                          ["Generating insights", "✓", "text-indigo-300"],
                          ["AI remediation", "•", "text-indigo-300"],
                          ["Ready for review", "○", "text-gray-500"],
                        ].map(([label, icon, color]) => (
                          <div key={label} className="flex items-center gap-2">
                            <span className={color}>{icon}</span>
                            <span className="min-w-0 truncate text-[10px] text-gray-400">
                              {label}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-3 sm:p-4">
                      <h3 className="text-xs font-semibold">Recent activity</h3>
                      <div className="mt-4 space-y-4">
                        {activities.map((item) => (
                          <div key={item.label} className="flex gap-2">
                            <span className={`mt-1 h-2 w-2 shrink-0 rounded-full ${item.color}`} />
                            <div className="min-w-0">
                              <p className="truncate text-[10px] text-gray-300">{item.label}</p>
                              <p className="mt-1 text-[9px] text-gray-600">{item.time}</p>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>

                  <div className="mt-3 flex items-center justify-between gap-2 rounded-xl border border-indigo-300/10 bg-indigo-300/[0.035] px-3 py-3">
                    <span className="text-[10px] text-gray-300">✳ AI analysis overview</span>
                    <span className="text-[9px] text-gray-500">Demo preview</span>
                  </div>
                </div>
              </div>
            </div>

            <p className="mt-3 text-center text-[10px] text-gray-600">
              Illustrative interface · Demo data
            </p>
          </div>
        </section>

        {/* Features */}
        <section id="features" className="mx-auto max-w-7xl scroll-mt-16 px-6 py-20 sm:px-10 lg:px-12 lg:py-24">
          <div className="mb-12 text-center">
            <p className="mb-5 font-mono text-xs uppercase tracking-[0.2em] text-indigo-300">
              / Features
            </p>
            <h2 className="font-pixel text-[17px] leading-[2] tracking-normal sm:text-[21px]">
              BUILT FOR DEVELOPERS.
            </h2>
            <p className="mt-4 text-sm leading-7 text-gray-400 sm:text-base">
              Everything you need to analyze, improve, and ship your code.
            </p>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {features.map((feature) => (
              <article
                key={feature.number}
                className="group rounded-2xl border border-white/[0.09] bg-[#0c1019]/65 p-6 backdrop-blur-md transition duration-300 hover:-translate-y-1 hover:border-indigo-200/25 hover:bg-[#101522]/80"
              >
                <div className="flex items-center justify-between">
                  <div className="flex h-12 w-12 items-center justify-center rounded-xl border border-indigo-200/20 bg-indigo-200/[0.05] text-xl text-indigo-200">
                    {feature.icon}
                  </div>
                  <span className="font-mono text-[10px] text-gray-600">
                    {feature.number}
                  </span>
                </div>
                <h3 className="mt-6 text-base font-semibold">{feature.title}</h3>
                <p className="mt-3 min-h-[66px] text-sm leading-6 text-gray-400">
                  {feature.description}
                </p>
                <div className="mt-5 text-right text-lg text-gray-500 transition group-hover:translate-x-1 group-hover:text-indigo-200">
                  →
                </div>
              </article>
            ))}
          </div>
        </section>

        {/* Workflow */}
        <section id="workflow" className="scroll-mt-16 border-y border-white/[0.07] bg-[#0b0e16]/60">
          <div className="mx-auto max-w-7xl px-6 py-20 sm:px-10 lg:px-12 lg:py-24">
            <p className="font-mono text-xs uppercase tracking-[0.2em] text-indigo-300">
              / Workflow
            </p>
            <h2 className="font-pixel mt-5 text-[17px] leading-[2] tracking-normal sm:text-[21px]">
              CODE TO DEPLOYMENT.
            </h2>
            <p className="mt-5 max-w-2xl text-sm leading-7 text-gray-400 sm:text-base">
              A connected workflow for understanding your code, finding
              problems, applying improvements, and preparing deployments.
            </p>

            <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {[
                ["01", "Connect", "Choose your GitHub repository."],
                ["02", "Analyze", "Inspect code and identify issues."],
                ["03", "Improve", "Review AI-generated suggestions."],
                ["04", "Deploy", "Monitor deployment status and logs."],
              ].map(([number, title, description]) => (
                <div key={number} className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-5">
                  <span className="font-mono text-xs text-indigo-300">/ {number}</span>
                  <h3 className="mt-5 font-semibold">{title}</h3>
                  <p className="mt-2 text-sm leading-6 text-gray-400">{description}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Call to action */}
        <section className="mx-auto max-w-7xl px-6 py-20 sm:px-10 lg:px-12 lg:py-24">
          <div className="relative overflow-hidden rounded-3xl border border-white/10 bg-[#0c111d]/80 px-6 py-14 text-center sm:px-12 sm:py-20">
            <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_50%_100%,rgba(129,140,248,0.10),transparent_65%)]" />
            <div className="relative">
              <p className="font-mono text-xs uppercase tracking-[0.2em] text-indigo-300">
                Your next deployment starts here
              </p>
              <h2 className="font-pixel mx-auto mt-6 max-w-3xl text-[17px] leading-[2] tracking-normal sm:text-[21px]">
                BUILD SMARTER. SHIP FASTER.
              </h2>
              <p className="mx-auto mt-5 max-w-xl text-sm leading-7 text-gray-400 sm:text-base">
                Explore a unified workspace for repository analysis, AI-assisted
                fixes, and deployment insights.
              </p>
              <Link
                href="/login"
                className="mt-8 inline-flex items-center gap-3 rounded-xl bg-white px-6 py-4 text-sm font-semibold text-black transition hover:bg-gray-200"
              >
                Get started <span>→</span>
              </Link>
            </div>
          </div>
        </section>

        {/* Footer */}
        <footer className="border-t border-white/[0.07]">
          <div className="mx-auto flex max-w-7xl flex-col gap-4 px-6 py-7 text-xs text-gray-500 sm:flex-row sm:items-center sm:justify-between sm:px-10 lg:px-12">
            <Link href="/" className="text-sm font-semibold text-gray-300">
              Agent<span className="text-indigo-300">Cloud</span>
            </Link>
            <p>Intelligence for your development workflow.</p>
            <div className="flex gap-5">
              <Link href="/about" className="transition hover:text-white">About</Link>
              <Link href="/login" className="transition hover:text-white">Log in</Link>
            </div>
          </div>
        </footer>
      </div>
    </main>
  );
}
