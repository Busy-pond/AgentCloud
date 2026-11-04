
"use client";

import Link from "next/link";
import Image from "next/image";
import Navbar from "@/components/layout/Navbar";
import type { ReactNode } from "react";

const features = [
  {
    number: "01",
    title: "Repository connection",
    description:
      "Bring your GitHub repositories into one workspace and organize your codebase.",
    icon: "⌘",
  },
  {
    number: "02",
    title: "Intelligent code analysis",
    description:
      "Explore your codebase, identify potential issues, and understand areas that need attention.",
    icon: "⌕",
  },
  {
    number: "03",
    title: "AI-assisted fixes",
    description:
      "Explore AI-powered suggestions and remediation workflows to improve your code.",
    icon: "✳",
  },
  {
    number: "04",
    title: "Deployment workflow",
    description:
      "Keep track of your deployment workflow and manage your development process.",
    icon: "↗",
  },
];

const teamMembers = [
  {
    name: "Srishti Sinha",
    role: "Frontend Developer",
    image: "/team/girl.png",
    color: "#3987ff",
    contribution:
      "Developed the AgentCloud dashboard, project management, analysis results, testing, and deployment interfaces.",
    tags: ["Dashboard", "Project UI", "Deployment"],
  },
  {
    name: "Anushka Gahlowt",
    role: "Frontend Developer",
    image: "/team/girl.png",
    color: "#a477ff",
    contribution:
      "Developed authentication, GitHub integration, job monitoring, logs and results visualization, and frontend testing.",
    tags: ["Authentication", "GitHub", "Monitoring"],
  },
  {
    name: "Shaivi Pandey",
    role: "Backend Developer",
    image: "/team/girl.png",
    color: "#f052a0",
    contribution:
      "Developed backend APIs, authentication, GitHub integration, project management, database functionality, and security.",
    tags: ["Backend APIs", "Database", "Security"],
  },
  {
    name: "Rinav Vaish",
    role: "Backend & Orchestration Developer",
    image: "/team/boy.png",
    color: "#16c9e8",
    contribution:
      "Developed job orchestration, service integration, deployment pipeline, and error handling.",
    tags: ["Orchestration", "Services", "Deployment"],
  },
  {
    name: "Rohan Das",
    role: "Repository Analysis Engineer",
    image: "/team/boy.png",
    color: "#f5ad32",
    contribution:
      "Developed repository analysis for project structure, dependencies, configuration, commands, and frontend-backend relationships.",
    tags: ["Code Analysis", "Dependencies", "Architecture"],
  },
  {
    name: "Shreya",
    role: "Docker & Sandbox Engineer",
    image: "/team/girl.png",
    color: "#f05279",
    contribution:
      "Developed secure sandboxing, Docker infrastructure, application testing, health checks, logging, and cleanup.",
    tags: ["Docker", "Sandbox", "Infrastructure"],
  },
];

const steps = [
  {
    number: "01",
    title: "Connect",
    description: "Connect your GitHub repository to your workspace.",
  },
  {
    number: "02",
    title: "Analyze",
    description: "Explore your codebase and discover potential issues.",
  },
  {
    number: "03",
    title: "Improve",
    description: "Review AI-assisted insights and suggested fixes.",
  },
  {
    number: "04",
    title: "Deploy",
    description: "Manage your deployment workflow from one place.",
  },
];

function Logo() {
  return (
    <Link href="/" className="flex items-center gap-3">
      <span className="flex h-10 w-10 items-center justify-center rounded-xl border border-white/10 bg-white/[0.04] text-xl text-[#a5b4fc]">
        ◈
      </span>
      <span className="font-serif text-xl font-bold tracking-tight text-white">
        Agent<span className="text-[#a5b4fc]">Cloud</span>
      </span>
    </Link>
  );
}

function PixelHeading({ children }: { children: ReactNode }) {
  return (
    <h2
      className="text-xl font-bold uppercase leading-[1.9] tracking-normal sm:text-2xl"
      style={{ fontFamily: "'Press Start 2P', monospace" }}
    >
      {children}
    </h2>
  );
}

function TeamSection() {
  return (
    <section id="team" className="scroll-mt-10 py-24">
      <div className="mb-12 flex flex-col justify-between gap-7 lg:flex-row lg:items-end">
        <div>
          <div className="mb-7 inline-flex items-center gap-3 rounded-full border border-white/10 bg-white/[0.035] px-5 py-3 font-serif text-xs tracking-[0.16em] text-[#c3c9d8]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#a5b4fc]" />
            THE PEOPLE BEHIND AGENTCLOUD
          </div>

          <PixelHeading>
            MEET THE
            <br />
            <span className="text-[#a5b4fc]">TEAM.</span>
          </PixelHeading>

          <p className="mt-6 max-w-xl font-serif text-sm leading-7 text-[#929aaa]">
            Six contributors. Different areas of expertise. One shared
            goal — building a smarter development workspace.
          </p>
        </div>

        <div className="flex w-fit items-center gap-4 rounded-2xl border border-white/[0.09] bg-[#0e1014] px-5 py-4">
          <span className="font-mono text-3xl font-bold text-[#a5b4fc]">
            06
          </span>
          <div>
            <p className="font-serif text-sm text-white">Team members</p>
            <p className="mt-1 text-xs text-[#737d90]">
              Working across the stack
            </p>
          </div>
        </div>
      </div>

      <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
        {teamMembers.map((member, index) => (
          <article
            key={member.name}
            className="group relative overflow-hidden rounded-[23px] border border-white/[0.09] bg-[#0b0e17] p-6 transition-all duration-300 hover:-translate-y-1.5 hover:border-white/20"
            style={{
              backgroundImage: `radial-gradient(ellipse at 10% 15%, ${member.color}12, transparent 65%)`,
            }}
          >
            <div
              className="pointer-events-none absolute -right-20 -top-20 h-52 w-52 rounded-full opacity-0 blur-[85px] transition-opacity duration-500 group-hover:opacity-100"
              style={{ backgroundColor: member.color }}
            />

            <div className="relative flex min-h-[155px] items-center gap-5">
              <div className="relative flex h-[145px] w-[125px] shrink-0 items-center justify-center overflow-hidden rounded-2xl border border-white/[0.06] bg-black/20">
                <div
                  className="absolute h-24 w-24 rounded-full opacity-20 blur-3xl"
                  style={{ backgroundColor: member.color }}
                />

                <Image
                  src={member.image}
                  alt={`${member.name} illustrated avatar`}
                  width={125}
                  height={145}
                  className="relative z-10 h-full w-full object-contain object-bottom transition-transform duration-300 group-hover:scale-110"
                />

                <span
                  className="absolute bottom-3 left-3 z-20 h-1.5 w-1.5 rounded-full"
                  style={{ backgroundColor: member.color }}
                />
              </div>

              <div className="min-w-0 flex-1">
                <span
                  className="inline-block max-w-full rounded-full border px-3 py-1.5 text-[10px] leading-4"
                  style={{
                    color: member.color,
                    borderColor: `${member.color}55`,
                    backgroundColor: `${member.color}12`,
                  }}
                >
                  {member.role}
                </span>

                <h3 className="mt-5 font-serif text-xl font-bold text-white">
                  {member.name}
                </h3>

                <div
                  className="mt-4 h-px w-full"
                  style={{ backgroundColor: `${member.color}35` }}
                />
              </div>
            </div>

            <div className="relative mt-7">
              <p className="mb-3 font-mono text-[9px] tracking-[0.2em] text-[#727d92]">
                CONTRIBUTION
              </p>

              <p className="min-h-[105px] font-serif text-sm leading-7 text-[#a2aabb]">
                {member.contribution}
              </p>
            </div>

            <div className="relative mt-5 flex flex-wrap gap-2">
              {member.tags.map((tag) => (
                <span
                  key={tag}
                  className="rounded-full border border-white/[0.08] bg-white/[0.035] px-3 py-1.5 text-[10px] text-[#aeb6c8]"
                >
                  {tag}
                </span>
              ))}
            </div>

            <div
              className="absolute bottom-0 left-0 h-[2px] w-0 transition-all duration-500 group-hover:w-full"
              style={{ backgroundColor: member.color }}
            />

            <span className="absolute right-6 top-6 font-mono text-[10px] text-[#69738a]">
              0{index + 1}
            </span>
          </article>
        ))}
      </div>

      <div className="mt-8 flex flex-col justify-between gap-3 rounded-2xl border border-white/[0.07] bg-white/[0.02] px-6 py-5 sm:flex-row sm:items-center">
        <p className="font-serif text-sm text-[#a0a7b5]">
          Different disciplines. One collaborative engineering team.
        </p>
        <span className="font-mono text-[10px] tracking-[0.16em] text-[#899bff]">
          TEAM AGENTCLOUD
        </span>
      </div>
    </section>
  );
}

export default function AboutPage() {
  return (
    <main className="relative min-h-screen overflow-hidden bg-[#080a0d] text-white">
      {/* Ambient background */}
      <div className="pointer-events-none absolute -left-40 top-40 h-[450px] w-[450px] rounded-full bg-[#102b38]/20 blur-[140px]" />
      <div className="pointer-events-none absolute -right-20 top-[30%] h-[450px] w-[450px] rounded-full bg-[#26346c]/15 blur-[140px]" />

      <div className="relative z-10 mx-auto max-w-[1440px] px-6 pb-20 sm:px-10 lg:px-16">
        {/* Shared Navigation */}
        <Navbar />

        {/* Hero */}
        <section className="relative py-24 sm:py-32">
          <div className="mb-8 inline-flex items-center gap-3 rounded-full border border-white/10 bg-white/[0.035] px-5 py-3 font-serif text-xs tracking-[0.16em] text-[#c3c9d8]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#a5b4fc]" />
            ABOUT AGENTCLOUD
          </div>

          <h1
            className="text-2xl font-bold uppercase leading-[1.9] tracking-normal sm:text-3xl lg:text-4xl"
            style={{ fontFamily: "'Press Start 2P', monospace" }}
          >
            CODE BETTER.
            <br />
            <span className="text-[#a5b4fc]">BUILD SMARTER.</span>
          </h1>

          <p className="mt-8 max-w-2xl font-serif text-base leading-8 text-[#a0a7b5] sm:text-lg">
            AgentCloud brings repository management, code analysis,
            AI-assisted improvements, and deployment workflows together
            in one unified development workspace.
          </p>

          <div className="mt-9 flex flex-wrap gap-4">
            <Link
              href="/projects"
              className="rounded-2xl bg-white px-7 py-4 font-serif text-sm font-semibold text-black transition hover:bg-[#dce3ff]"
            >
              Explore workspace →
            </Link>

            <Link
              href="#workflow"
              className="rounded-2xl border border-white/10 px-7 py-4 font-serif text-sm text-white transition hover:border-white/25 hover:bg-white/[0.04]"
            >
              How it works
            </Link>
          </div>
        </section>

        {/* Mission */}
        <section className="grid gap-8 border-y border-white/[0.08] py-16 lg:grid-cols-[0.8fr_1.2fr] lg:gap-20">
          <div>
            <p className="font-mono text-[10px] tracking-[0.22em] text-[#899bff]">
              THE IDEA
            </p>

            <div className="mt-5">
              <PixelHeading>
                ONE
                <br />
                WORKSPACE.
                <br />
                <span className="text-[#a5b4fc]">ONE FLOW.</span>
              </PixelHeading>
            </div>
          </div>

          <div className="flex flex-col justify-center gap-5 font-serif text-base leading-8 text-[#a0a7b5]">
            <p>
              Software development involves multiple moving parts.
              Understanding a codebase, identifying issues, improving
              code, and managing deployments can mean switching between
              different tools and workflows.
            </p>

            <p>
              AgentCloud aims to bring these activities closer together
              through a unified workspace, helping developers navigate
              their development process with greater clarity.
            </p>
          </div>
        </section>

        {/* Features */}
        <section id="features" className="scroll-mt-10 py-20">
          <div className="mb-10">
            <p className="font-mono text-[10px] tracking-[0.22em] text-[#899bff]">
              WHAT IT OFFERS
            </p>

            <div className="mt-5">
              <PixelHeading>
                BUILT FOR
                <br />
                <span className="text-[#a5b4fc]">YOUR WORKFLOW.</span>
              </PixelHeading>
            </div>
          </div>

          <div className="grid gap-5 sm:grid-cols-2">
            {features.map((feature) => (
              <article
                key={feature.number}
                className="group relative overflow-hidden rounded-[22px] border border-white/[0.09] bg-[#0e1014]/90 p-7 transition-all duration-300 hover:-translate-y-1 hover:border-[#899bff]/35"
              >
                <div className="pointer-events-none absolute -right-16 -top-16 h-40 w-40 rounded-full bg-[#6479ff]/[0.06] blur-3xl transition group-hover:bg-[#6479ff]/[0.13]" />

                <div className="relative flex items-center justify-between">
                  <span className="font-mono text-xs text-[#899bff]">
                    {feature.number}
                  </span>
                  <span className="text-2xl text-[#a5b4fc]">
                    {feature.icon}
                  </span>
                </div>

                <h3 className="relative mt-9 font-serif text-xl font-semibold text-white">
                  {feature.title}
                </h3>

                <p className="relative mt-3 max-w-md font-serif text-sm leading-7 text-[#929aaa]">
                  {feature.description}
                </p>
              </article>
            ))}
          </div>
        </section>

        {/* Team */}
        <TeamSection />

        {/* Workflow */}
        <section
          id="workflow"
          className="scroll-mt-10 rounded-[26px] border border-white/[0.09] bg-[#0e1014]/90 p-7 sm:p-10 lg:p-12"
        >
          <div className="mb-12">
            <p className="font-mono text-[10px] tracking-[0.22em] text-[#899bff]">
              THE PROCESS
            </p>

            <div className="mt-5">
              <PixelHeading>
                FROM CODEBASE
                <br />
                <span className="text-[#a5b4fc]">TO DEPLOYMENT.</span>
              </PixelHeading>
            </div>
          </div>

          <div className="grid gap-9 sm:grid-cols-2 lg:grid-cols-4">
            {steps.map((step, index) => (
              <div key={step.number} className="relative">
                {index !== steps.length - 1 && (
                  <div className="absolute left-12 top-5 hidden h-px w-[calc(100%-25px)] bg-gradient-to-r from-[#899bff]/50 to-transparent lg:block" />
                )}

                <span className="relative flex h-10 w-10 items-center justify-center rounded-xl border border-[#899bff]/25 bg-[#899bff]/[0.07] font-mono text-xs text-[#a5b4fc]">
                  {step.number}
                </span>

                <h3 className="mt-6 font-serif text-lg font-semibold text-white">
                  {step.title}
                </h3>

                <p className="mt-3 font-serif text-sm leading-7 text-[#929aaa]">
                  {step.description}
                </p>
              </div>
            ))}
          </div>
        </section>

        {/* CTA */}
        <section className="py-24 text-center">
          <p className="font-mono text-[10px] tracking-[0.22em] text-[#899bff]">
            YOUR NEXT BUILD STARTS HERE
          </p>

          <div className="mt-7">
            <PixelHeading>
              READY TO
              <br />
              <span className="text-[#a5b4fc]">GET BUILDING?</span>
            </PixelHeading>
          </div>

          <p className="mx-auto mt-6 max-w-lg font-serif text-sm leading-7 text-[#929aaa]">
            Bring your repositories together and explore a more connected
            development workflow.
          </p>

          <Link
            href="/projects"
            className="mt-9 inline-flex rounded-full bg-white px-8 py-4 font-serif text-sm font-semibold text-black transition hover:bg-[#dce3ff]"
          >
            Enter AgentCloud ↗
          </Link>
        </section>

        {/* Footer */}
        <footer className="flex flex-col justify-between gap-5 border-t border-white/[0.08] pt-7 sm:flex-row sm:items-center">
          <Logo />

          <p className="font-serif text-xs text-[#687182]">
            Build. Analyze. Deploy. All in one place.
          </p>

          <Link
            href="/"
            className="font-serif text-xs text-[#8992a2] transition hover:text-white"
          >
            Back to home ↑
          </Link>
        </footer>
      </div>
    </main>
  );
}
