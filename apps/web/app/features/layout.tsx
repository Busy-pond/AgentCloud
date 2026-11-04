"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  FolderGit2,
  Terminal,
  Sparkles,
  ShieldCheck,
  ChevronRight,
  BookOpen,
  ArrowRight,
} from "lucide-react";
import PublicNavbar from "@/components/layout/PublicNavbar";

const featureNavItems = [
  {
    phase: "01",
    title: "AST & Dependency Scanner",
    href: "/features/scanner",
    icon: FolderGit2,
    summary: "Static syntax tree analysis & framework inspection",
  },
  {
    phase: "02",
    title: "Isolated Ephemeral Sandboxes",
    href: "/features/sandbox",
    icon: Terminal,
    summary: "Dockerized execution & live ANSI telemetry",
  },
  {
    phase: "03",
    title: "Autonomous AI Remediation",
    href: "/features/remediation",
    icon: Sparkles,
    summary: "Iterative diff synthesis & auto-verification",
  },
  {
    phase: "04",
    title: "Cryptographic Gatekeeper",
    href: "/features/gatekeeper",
    icon: ShieldCheck,
    summary: "SHA-256 digest lock & Traefik live ingress",
  },
];

export default function FeaturesLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();

  return (
    <div className="min-h-screen bg-[#09090b] text-zinc-100 flex flex-col">
      <PublicNavbar />

      <div className="mx-auto flex-1 w-full max-w-7xl px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          {/* Sticky Left Navigation Sidebar */}
          <aside className="lg:col-span-4 lg:sticky lg:top-20 space-y-6">
            <div className="rounded-xl border border-zinc-800 bg-[#121215] p-5 shadow-xl">
              <div className="flex items-center gap-2 pb-4 border-b border-zinc-800/80">
                <BookOpen className="h-4 w-4 text-cyan-400" />
                <span className="font-mono text-xs font-semibold uppercase tracking-wider text-zinc-300">
                  Pipeline Architecture
                </span>
              </div>

              <nav className="mt-4 space-y-1.5">
                {featureNavItems.map((item) => {
                  const isActive = pathname === item.href;
                  const Icon = item.icon;

                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      className={`group flex items-start gap-3 rounded-lg p-2.5 transition-all ${
                        isActive
                          ? "bg-zinc-800/90 border border-zinc-700 shadow-sm"
                          : "hover:bg-zinc-900/60 border border-transparent text-zinc-400 hover:text-zinc-200"
                      }`}
                    >
                      <span
                        className={`mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded border font-mono text-[11px] transition-colors ${
                          isActive
                            ? "border-cyan-500/50 bg-cyan-950/40 text-cyan-400 font-bold"
                            : "border-zinc-800 bg-zinc-950 text-zinc-500 group-hover:border-zinc-700 group-hover:text-zinc-300"
                        }`}
                      >
                        {item.phase}
                      </span>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center justify-between">
                          <p
                            className={`text-xs font-medium tracking-tight ${
                              isActive ? "text-white font-semibold" : "text-zinc-300 group-hover:text-white"
                            }`}
                          >
                            {item.title}
                          </p>
                          <ChevronRight
                            className={`h-3 w-3 shrink-0 transition-transform ${
                              isActive
                                ? "text-cyan-400 translate-x-0.5"
                                : "text-zinc-600 opacity-0 group-hover:opacity-100"
                            }`}
                          />
                        </div>
                        <p className="mt-0.5 text-[11px] text-zinc-500 line-clamp-1 leading-normal">
                          {item.summary}
                        </p>
                      </div>
                    </Link>
                  );
                })}
              </nav>

              <div className="mt-6 pt-5 border-t border-zinc-800/80">
                <Link
                  href="/signup"
                  className="flex items-center justify-center gap-1.5 w-full rounded-md bg-zinc-100 py-2 px-3 text-xs font-semibold text-zinc-950 transition-colors hover:bg-white"
                >
                  <span>Launch Workspace Free</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>
          </aside>

          {/* Feature Deep Dive Content Area */}
          <main className="lg:col-span-8 min-w-0">
            {children}
          </main>
        </div>
      </div>
    </div>
  );
}

