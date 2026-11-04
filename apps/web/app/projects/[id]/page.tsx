"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { motion } from "motion/react";
import {
  FolderGit2,
  Layers,
  Terminal,
  Sparkles,
  Settings,
  ExternalLink,
  ChevronRight,
} from "lucide-react";
import Navbar from "@/components/layout/Navbar";
import RepositoryScannerView from "@/components/scanner/RepositoryScannerView";
import FinalDeploymentView from "@/components/deployment/FinalDeploymentView";
import { deploymentsApi } from "@/lib/api/deploymentsApi";
import { projectsApi } from "@/lib/api/projectsApi";
import { DeploymentRecord, Project } from "@/lib/api/types";

function ProjectDetailContent() {
  const params = useParams<{ id: string }>();
  const id = params?.id || "agentcloud-demo";

  const [project, setProject] = useState<Project | null>(null);
  const [deployment, setDeployment] = useState<DeploymentRecord | null>(null);
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    setLoading(true);
    try {
      const p = await projectsApi.getById(id);
      setProject(p);

      try {
        const d = await deploymentsApi.getDeployment(id);
        setDeployment(d);
      } catch {
        // Fallback deployment record if not found
        setDeployment({
          id,
          repository: { full_name: p.repo || "agentcloud/service" },
          state: "RUNNING",
          version: 1,
          slug: "fastapi-service",
          url: "http://fastapi-service.apps.localhost:8080",
        });
      }
    } catch (err) {
      console.error("Error loading project:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [id]);

  const appUrl = deployment?.url || `http://fastapi-service.apps.localhost:8080`;

  return (
    <main className="min-h-screen bg-[#090a0d] text-white">
      {/* Background Glow */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute left-1/2 top-0 h-[400px] w-[600px] -translate-x-1/2 rounded-full bg-cyan-500/[0.05] blur-[120px]" />
      </div>

      <div className="relative z-10 mx-auto max-w-[1440px] px-6 sm:px-10 lg:px-16">
        <Navbar />

        {/* Project Header Bar */}
        <section className="pb-8 pt-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              {/* Breadcrumbs */}
              <div className="flex items-center gap-2 font-mono text-xs text-gray-400">
                <Link href="/projects" className="hover:text-white transition-colors">
                  Projects
                </Link>
                <ChevronRight className="h-3.5 w-3.5 text-gray-600" />
                <span className="text-cyan-400">{project?.name || id}</span>
              </div>

              <div className="mt-2 flex items-center gap-3">
                <h1 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
                  {project?.name || "Application Workspace"}
                </h1>
                <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-0.5 text-xs font-medium text-emerald-300">
                  ● {deployment?.state || "RUNNING"}
                </span>
              </div>

              <p className="mt-1 text-sm text-gray-400 font-mono">
                {project?.repo || "github.com/agentcloud/fastapi-service"}
              </p>
            </div>

            {/* Quick action buttons */}
            <div className="flex items-center gap-3">
              <Link
                href={`/projects/${id}/deploy`}
                className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-600 to-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-lg shadow-cyan-950/40 hover:brightness-110"
              >
                <Terminal className="h-4 w-4" />
                Deployment Console
              </Link>
              <a
                href={appUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/[0.04] px-4 py-2 text-xs font-medium text-gray-300 hover:bg-white/10 hover:text-white"
              >
                <span>Live App</span>
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>
          </div>

          {/* Navigation Tabs */}
          <div className="mt-8 flex flex-wrap items-center gap-2 border-b border-white/[0.08] pb-1">
            <Link
              href={`/projects/${id}`}
              className="flex items-center gap-2 rounded-t-xl border-b-2 border-cyan-400 bg-white/[0.04] px-4 py-2.5 text-xs font-semibold text-white shadow-sm"
            >
              <Layers className="h-4 w-4 text-cyan-400" />
              <span>Overview & Scanner</span>
            </Link>

            <Link
              href={`/projects/${id}/deploy`}
              className="flex items-center gap-2 rounded-t-xl px-4 py-2.5 text-xs font-medium text-gray-400 transition-colors hover:bg-white/[0.02] hover:text-white"
            >
              <Terminal className="h-4 w-4 text-indigo-400" />
              <span>Pipeline & Sandbox Tester</span>
            </Link>

            <Link
              href={`/projects/${id}/fixes`}
              className="flex items-center gap-2 rounded-t-xl px-4 py-2.5 text-xs font-medium text-gray-400 transition-colors hover:bg-white/[0.02] hover:text-white"
            >
              <Sparkles className="h-4 w-4 text-amber-400" />
              <span>Remediation Agent & Diff</span>
            </Link>

            <Link
              href={`/projects/${id}/settings`}
              className="flex items-center gap-2 rounded-t-xl px-4 py-2.5 text-xs font-medium text-gray-400 transition-colors hover:bg-white/[0.02] hover:text-white"
            >
              <Settings className="h-4 w-4 text-gray-400" />
              <span>Settings & Secrets</span>
            </Link>
          </div>
        </section>

        {/* Content Body */}
        <section className="space-y-8 pb-20">
          {/* Subsystem 1: Repository Scanner View */}
          <RepositoryScannerView
            deploymentId={id}
            scanReport={deployment?.scan_report}
            onRefresh={loadData}
          />

          {/* Subsystem 4: Final Deployment Live View */}
          <FinalDeploymentView
            deploymentId={id}
            deployment={deployment}
            onRefresh={loadData}
          />
        </section>
      </div>
    </main>
  );
}

export default function ProjectDetailPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#090a0d] p-8 text-white">Loading workspace...</div>}>
      <ProjectDetailContent />
    </Suspense>
  );
}
