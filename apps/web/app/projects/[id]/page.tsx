"use client";

import { Suspense, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Navbar from "@/components/layout/Navbar";
import ProjectWorkspaceHeader from "@/components/deployment/ProjectWorkspaceHeader";
import RepositoryScannerView from "@/components/scanner/RepositoryScannerView";
import FinalDeploymentView from "@/components/deployment/FinalDeploymentView";
import WorkspaceCockpitSkeleton from "@/components/skeletons/WorkspaceCockpitSkeleton";
import { deploymentsApi } from "@/lib/api/deploymentsApi";
import { projectsApi } from "@/lib/api/projectsApi";
import { DeploymentRecord, Project } from "@/lib/api/types";

function ProjectDetailContent() {
  const params = useParams<{ id: string }>();
  const id = params?.id || "";

  const [project, setProject] = useState<Project | null>(null);
  const [deployment, setDeployment] = useState<DeploymentRecord | null>(null);
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    if (!id) return;
    try {
      const p = await projectsApi.getById(id);
      setProject(p);

      try {
        const d = await deploymentsApi.getDeployment(id);
        setDeployment(d);
      } catch {
        setDeployment({
          id,
          repository: { full_name: p.repo || p.name },
          state: p.status === "Deployed" ? "RUNNING" : "QUEUED",
          version: 1,
          slug: p.name.toLowerCase().replace(/[^a-z0-9]/g, "-"),
          url: "",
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

  return (
    <main className="min-h-screen bg-[#09090b] text-zinc-100">
      <Navbar />

      <div className="mx-auto max-w-[1440px] px-4 py-6 sm:px-6">
        {loading ? (
          <WorkspaceCockpitSkeleton />
        ) : (
          <>
            <ProjectWorkspaceHeader
              projectId={id}
              activeTab="overview"
              project={project}
              deployment={deployment}
              onRefresh={loadData}
            />

            <section className="space-y-6 py-6 pb-20">
              <RepositoryScannerView
                deploymentId={id}
                scanReport={deployment?.scan_report}
                onRefresh={loadData}
              />

              <FinalDeploymentView
                deploymentId={id}
                deployment={deployment}
                onRefresh={loadData}
              />
            </section>
          </>
        )}
      </div>
    </main>
  );
}

export default function ProjectDetailPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-[#09090b] p-8 text-xs text-zinc-400">
          Loading workspace...
        </div>
      }
    >
      <ProjectDetailContent />
    </Suspense>
  );
}
