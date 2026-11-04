"use client";

import Link from "next/link";
import Image from "next/image";
import PublicNavbar from "@/components/layout/PublicNavbar";

const features = [
  {
    id: "ast-scanner",
    number: "01",
    title: "Repository Connection & AST Scan",
    description:
      "Connect GitHub repositories and run automated static analysis across frameworks, databases, and environment specifications.",
  },
  {
    id: "sandboxes",
    number: "02",
    title: "Isolated Ephemeral Sandboxes",
    description:
      "Build and smoke-test every commit inside resource-capped Docker containers with live ANSI terminal telemetry.",
  },
  {
    id: "ai-remediation",
    number: "03",
    title: "Autonomous AI Remediation",
    description:
      "Synthesize minimal, verifiable diffs across up to 3 repair iterations to resolve containerization and runtime blockers.",
  },
  {
    id: "gatekeeper",
    number: "04",
    title: "Cryptographic Pre-Deployment Gate",
    description:
      "Enforce SHA-256 artifact digest verification and human-in-the-loop sign-off prior to Traefik ingress promotion.",
  },
];

const teamMembers = [
  {
    name: "Srishti Sinha",
    role: "Frontend Developer",
    image: "/team/girl.png",
    contribution:
      "Developed the AgentCloud dashboard, project management, analysis results, testing, and deployment interfaces.",
    tags: ["Dashboard", "Project UI", "Deployment"],
  },
  {
    name: "Anushka Gahlowt",
    role: "Frontend Developer",
    image: "/team/girl.png",
    contribution:
      "Developed authentication, GitHub integration, job monitoring, logs and results visualization, and frontend testing.",
    tags: ["Authentication", "GitHub", "Monitoring"],
  },
  {
    name: "Shaivi Pandey",
    role: "Backend Developer",
    image: "/team/girl.png",
    contribution:
      "Developed backend APIs, authentication, GitHub integration, project management, database functionality, and security.",
    tags: ["Backend APIs", "Database", "Security"],
  },
  {
    name: "Rinav Vaish",
    role: "Backend & Orchestration Developer",
    image: "/team/boy.png",
    contribution:
      "Developed job orchestration, service integration, deployment pipeline, and error handling.",
    tags: ["Orchestration", "Services", "Deployment"],
  },
  {
    name: "Rohan Das",
    role: "Repository Analysis Engineer",
    image: "/team/boy.png",
    contribution:
      "Developed repository analysis for project structure, dependencies, configuration, commands, and frontend-backend relationships.",
    tags: ["Code Analysis", "Dependencies", "Architecture"],
  },
  {
    name: "Shreya",
    role: "Docker & Sandbox Engineer",
    image: "/team/girl.png",
    contribution:
      "Developed secure sandboxing, Docker infrastructure, application testing, health checks, logging, and cleanup.",
    tags: ["Docker", "Sandbox", "Infrastructure"],
  },
];

export default function AboutPage() {
  return (
    <main className="min-h-screen bg-[#09090b] text-zinc-100">
      <PublicNavbar />

      <div className="mx-auto max-w-[1440px] px-4 py-10 sm:px-6">
        {/* Hero */}
        <section className="border-b border-zinc-800 pb-10">
          <span className="inline-flex items-center gap-2 rounded-full border border-zinc-800 bg-[#121215] px-3 py-1 font-mono text-[11px] text-zinc-300">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
            <span>SYSTEM ARCHITECTURE & ENGINEERING TEAM</span>
          </span>

          <h1 className="mt-4 text-2xl font-semibold tracking-tight text-zinc-100 sm:text-3xl">
            Autonomous Repository Analysis, Sandbox Testing & Deployment
          </h1>

          <p className="mt-3 max-w-2xl text-sm leading-relaxed text-zinc-400">
            AgentCloud unifies repository readiness scanning, isolated Docker sandbox verification, AI patch synthesis, and SHA-256 cryptographic deployment gates into a single developer console.
          </p>

          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              href="/projects"
              className="inline-flex h-8 items-center rounded-md bg-zinc-100 px-3.5 text-xs font-semibold text-zinc-950 hover:bg-white"
            >
              Open Projects Cockpit →
            </Link>
            <Link
              href="/projects/new"
              className="inline-flex h-8 items-center rounded-md border border-zinc-800 bg-[#121215] px-3.5 text-xs font-medium text-zinc-200 hover:border-zinc-700 hover:bg-zinc-900"
            >
              Import Repository
            </Link>
          </div>
        </section>

        {/* Architecture Pillars */}
        <section id="architecture" className="border-b border-zinc-800 py-10">
          <h2 className="text-base font-semibold text-zinc-100">
            4-Phase Execution Architecture
          </h2>
          <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {features.map((f) => (
              <div
                key={f.number}
                id={f.id}
                className="scroll-mt-20 rounded-lg border border-zinc-800 bg-[#121215] p-4 transition-colors hover:border-zinc-700"
              >
                <span className="font-mono text-xs text-zinc-500">
                  Phase {f.number}
                </span>
                <h3 className="mt-2 text-sm font-semibold text-zinc-100">
                  {f.title}
                </h3>
                <p className="mt-1.5 text-xs leading-relaxed text-zinc-400">
                  {f.description}
                </p>
              </div>
            ))}
          </div>
        </section>

        {/* Technical Deep Dive Specifications */}
        <section id="pipeline-spec" className="scroll-mt-20 border-b border-zinc-800 py-10">
          <h2 className="text-base font-semibold text-zinc-100">
            16-State OCC Finite State Machine
          </h2>
          <p className="mt-1 text-xs text-zinc-400">
            Every deployment follows strict Optimistic Concurrency Control transitions across 16 discrete states, eliminating race conditions between sandbox runners and cluster agents.
          </p>
          <div className="mt-4 overflow-hidden rounded-lg border border-zinc-800 bg-[#121215] p-4 font-mono text-xs text-zinc-300">
            <span className="text-zinc-500">// Pipeline State Sequence</span>
            <p className="mt-2 text-zinc-200">
              QUEUED → SCANNING → SANDBOX_PROVISIONING → BUILDING → TESTING → REMEDIATING → AWAITING_APPROVAL → DEPLOYING → RUNNING
            </p>
          </div>
        </section>

        <section id="sse-telemetry" className="scroll-mt-20 border-b border-zinc-800 py-10">
          <h2 className="text-base font-semibold text-zinc-100">
            Real-Time SSE Log Streaming Engine
          </h2>
          <p className="mt-1 text-xs text-zinc-400">
            Live container stdout/stderr is buffered into Redis Pub/Sub channels and multiplexed directly over Server-Sent Events to the client ANSI terminal with sub-50ms latency.
          </p>
        </section>

        {/* Engineering Team */}
        <section className="py-10">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold text-zinc-100">
                Engineering Contributors (06)
              </h2>
              <p className="text-xs text-zinc-400">
                Full-stack, orchestration, static analysis, and container runtime contributors.
              </p>
            </div>
          </div>

          <div className="mt-5 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {teamMembers.map((member, index) => (
              <article
                key={member.name}
                className="flex flex-col justify-between rounded-lg border border-zinc-800 bg-[#121215] p-4 transition-colors hover:border-zinc-700"
              >
                <div>
                  <div className="flex items-center gap-3.5">
                    <div className="relative h-14 w-14 shrink-0 overflow-hidden rounded-md border border-zinc-800 bg-zinc-950">
                      <Image
                        src={member.image}
                        alt={member.name}
                        width={56}
                        height={56}
                        className="h-full w-full object-contain object-bottom"
                      />
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center justify-between">
                        <h3 className="truncate text-sm font-semibold text-zinc-100">
                          {member.name}
                        </h3>
                        <span className="font-mono text-[10px] text-zinc-500">
                          0{index + 1}
                        </span>
                      </div>
                      <p className="mt-0.5 font-mono text-[11px] text-zinc-400">
                        {member.role}
                      </p>
                    </div>
                  </div>

                  <p className="mt-3 text-xs leading-relaxed text-zinc-400">
                    {member.contribution}
                  </p>
                </div>

                <div className="mt-4 flex flex-wrap gap-1.5 border-t border-zinc-800/80 pt-3">
                  {member.tags.map((tag) => (
                    <span
                      key={tag}
                      className="rounded border border-zinc-800 bg-zinc-900 px-2 py-0.5 font-mono text-[10px] text-zinc-300"
                    >
                      {tag}
                    </span>
                  ))}
                </div>
              </article>
            ))}
          </div>
        </section>
      </div>
    </main>
  );
}
