
"use client";

import { Suspense, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import Navbar from "@/components/layout/Navbar";
import type { Project } from "@/lib/projects";
import { getProjects, saveProjects } from "@/lib/projectStorage";

const inputClass =
  "mt-2 w-full rounded-xl border border-white/[0.10] bg-[#0a0d12] px-4 py-3.5 text-sm text-white outline-none transition placeholder:text-[#596273] focus:border-[#899bff]/60 focus:bg-[#10141c]";

function ProjectSettingsContent() {
  const params = useParams<{ id: string }>();
  const router = useRouter();

  const [project, setProject] = useState<Project | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [frontendRepo, setFrontendRepo] = useState("");
  const [backendRepo, setBackendRepo] = useState("");
  const [loaded, setLoaded] = useState(false);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [showDelete, setShowDelete] = useState(false);

  useEffect(() => {
    const found = getProjects().find((p) => p.id === params.id);

    if (found) {
      setProject(found);
      setName(found.name);
      setDescription(found.description);
      setFrontendRepo(found.frontendRepo || "");
      setBackendRepo(found.backendRepo || "");
    }

    setLoaded(true);
  }, [params.id]);

  function handleSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setMessage("");

    if (!project) return;

    if (!name.trim() || !description.trim()) {
      setError("Project name and description are required.");
      return;
    }

    const validGitHubUrl = (url: string) =>
      !url.trim() ||
      /^https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/?$/.test(url.trim());

    if (!validGitHubUrl(frontendRepo) || !validGitHubUrl(backendRepo)) {
      setError("Please enter valid GitHub repository URLs.");
      return;
    }

    setSaving(true);

    try {
      const updated: Project = {
        ...project,
        name: name.trim(),
        description: description.trim(),
        frontendRepo: frontendRepo.trim(),
        backendRepo: backendRepo.trim(),
        updated: "Just now",
      };

      const allProjects = getProjects();
      const updatedProjects = allProjects.map((p) =>
        p.id === project.id ? updated : p
      );

      saveProjects(updatedProjects);
      setProject(updated);
      setMessage("Your project settings have been saved.");
    } catch {
      setError("Unable to save your changes. Please try again.");
    } finally {
      setSaving(false);
    }
  }

  function handleDelete() {
    if (!project) return;

    const remaining = getProjects().filter(
      (p) => p.id !== project.id
    );

    saveProjects(remaining);
    router.push("/projects");
  }

  if (!loaded) {
    return (
      <main className="min-h-screen bg-[#080a0d] px-6 py-10 sm:px-10">
        <div className="mx-auto max-w-[1440px]">
          <Navbar />
          <div className="mt-10 h-64 animate-pulse rounded-2xl border border-white/10 bg-[#0e1014]" />
        </div>
      </main>
    );
  }

  if (!project) {
    return (
      <main className="relative flex min-h-screen flex-col bg-[#080a0d] px-6 text-center text-white sm:px-10">
        <div className="mx-auto w-full max-w-[1440px]">
          <Navbar />
        </div>

        <div className="flex flex-1 flex-col items-center justify-center">
          <p className="font-mono text-xs tracking-widest text-[#899bff]">
            PROJECT NOT FOUND
          </p>

          <h1
            className="mt-6 text-xl"
            style={{ fontFamily: "'Press Start 2P', monospace" }}
          >
            NOT FOUND.
          </h1>

          <Link
            href="/projects"
            className="mt-8 rounded-full bg-white px-6 py-3 font-serif text-sm font-semibold text-black transition hover:bg-[#dce3ff]"
          >
            Back to projects
          </Link>
        </div>
      </main>
    );
  }

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#080a0d] text-white">
      {/* Ambient background */}
      <div className="pointer-events-none absolute -left-40 top-40 h-[450px] w-[450px] rounded-full bg-[#102b38]/20 blur-[140px]" />
      <div className="pointer-events-none absolute -right-20 top-[35%] h-[400px] w-[400px] rounded-full bg-[#26346c]/15 blur-[140px]" />

      <div className="relative z-10 mx-auto max-w-[1440px] px-6 pb-20 sm:px-10 lg:px-16">
        {/* Shared Navigation */}
        <Navbar />

        {/* Back to project */}
        <div className="mt-7">
          <Link
            href={`/projects/${project.id}`}
            className="inline-flex items-center gap-2 font-serif text-sm text-[#c3c9d8] transition hover:text-white"
          >
            <span>â†</span>
            Back to project
          </Link>
        </div>

        {/* Page heading */}
        <section className="pb-10 pt-16 sm:pt-20">
          <div className="mb-7 inline-flex items-center gap-3 rounded-full border border-white/10 bg-white/[0.035] px-5 py-3 font-serif text-xs tracking-[0.16em] text-[#c3c9d8]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#a5b4fc]" />
            WORKSPACE <span className="text-[#525b70]">/</span> SETTINGS
          </div>

          <h1
            className="text-2xl font-bold uppercase leading-[1.8] tracking-normal sm:text-3xl"
            style={{ fontFamily: "'Press Start 2P', monospace" }}
          >
            PROJECT
            <br />
            <span className="text-[#a5b4fc]">SETTINGS.</span>
          </h1>

          <p className="mt-6 max-w-xl font-serif text-base leading-8 text-[#a0a7b5]">
            Manage your project information and repository details.
          </p>
        </section>

        {/* Settings layout */}
        <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px] lg:items-start">
          <form
            onSubmit={handleSave}
            className="rounded-[22px] border border-white/[0.09] bg-[#0e1014]/90 p-6 sm:p-9"
          >
            {/* General information */}
            <div className="mb-8 border-b border-white/[0.08] pb-6">
              <p className="font-mono text-[10px] tracking-[0.22em] text-[#899bff]">
                GENERAL
              </p>

              <h2 className="mt-3 font-serif text-2xl font-semibold">
                Project information
              </h2>
            </div>

            <div className="space-y-6">
              <div>
                <label
                  htmlFor="name"
                  className="font-serif text-sm text-[#dce0e9]"
                >
                  Project name
                </label>

                <input
                  id="name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  maxLength={80}
                  required
                  className={inputClass}
                />
              </div>

              <div>
                <label
                  htmlFor="description"
                  className="font-serif text-sm text-[#dce0e9]"
                >
                  Description
                </label>

                <textarea
                  id="description"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  rows={4}
                  maxLength={500}
                  required
                  className={`${inputClass} resize-none`}
                />
              </div>
            </div>

            {/* Repository settings */}
            <div className="mb-7 mt-10 border-b border-white/[0.08] pb-6">
              <p className="font-mono text-[10px] tracking-[0.22em] text-[#899bff]">
                SOURCE CODE
              </p>

              <h2 className="mt-3 font-serif text-2xl font-semibold">
                Repository settings
              </h2>
            </div>

            <div className="space-y-6">
              <div>
                <label
                  htmlFor="frontend"
                  className="font-serif text-sm text-[#dce0e9]"
                >
                  Frontend repository
                </label>

                <input
                  id="frontend"
                  type="url"
                  value={frontendRepo}
                  onChange={(e) => setFrontendRepo(e.target.value)}
                  placeholder="https://github.com/username/frontend"
                  className={inputClass}
                />
              </div>

              <div>
                <label
                  htmlFor="backend"
                  className="font-serif text-sm text-[#dce0e9]"
                >
                  Backend repository
                </label>

                <input
                  id="backend"
                  type="url"
                  value={backendRepo}
                  onChange={(e) => setBackendRepo(e.target.value)}
                  placeholder="https://github.com/username/backend"
                  className={inputClass}
                />
              </div>
            </div>

            {/* Error message */}
            {error && (
              <p className="mt-6 rounded-xl border border-rose-400/20 bg-rose-400/[0.07] px-4 py-3 text-sm text-rose-300">
                {error}
              </p>
            )}

            {/* Success message */}
            {message && (
              <p className="mt-6 rounded-xl border border-emerald-400/20 bg-emerald-400/[0.07] px-4 py-3 text-sm text-emerald-300">
                {message}
              </p>
            )}

            {/* Form actions */}
            <div className="mt-10 flex flex-col-reverse justify-between gap-3 border-t border-white/[0.08] pt-7 sm:flex-row">
              <Link
                href={`/projects/${project.id}`}
                className="rounded-full border border-white/10 px-6 py-3.5 text-center font-serif text-sm text-[#b4bbc9] transition hover:border-white/25 hover:text-white"
              >
                Cancel
              </Link>

              <button
                type="submit"
                disabled={saving}
                className="rounded-full bg-white px-7 py-3.5 font-serif text-sm font-semibold text-black transition hover:bg-[#dce3ff] disabled:cursor-not-allowed disabled:opacity-60"
              >
                {saving ? "Saving..." : "Save changes â†—"}
              </button>
            </div>
          </form>

          {/* Sidebar */}
          <aside className="space-y-5">
            {/* Project details */}
            <div className="rounded-[22px] border border-white/[0.09] bg-[#0e1014]/90 p-6">
              <p className="font-mono text-[10px] tracking-[0.2em] text-[#899bff]">
                PROJECT DETAILS
              </p>

              <div className="mt-6 space-y-5">
                <div>
                  <p className="font-serif text-xs text-[#737d90]">
                    Project ID
                  </p>

                  <p className="mt-2 break-all font-mono text-xs text-[#c3c9d8]">
                    {project.id}
                  </p>
                </div>

                <div className="h-px bg-white/[0.08]" />

                <div>
                  <p className="font-serif text-xs text-[#737d90]">
                    Current status
                  </p>

                  <p className="mt-2 font-serif text-sm text-white">
                    {project.status}
                  </p>
                </div>

                <div className="h-px bg-white/[0.08]" />

                <div>
                  <p className="font-serif text-xs text-[#737d90]">
                    Last updated
                  </p>

                  <p className="mt-2 font-serif text-sm text-white">
                    {project.updated}
                  </p>
                </div>
              </div>
            </div>

            {/* Danger zone */}
            <div className="rounded-[22px] border border-rose-400/15 bg-[#100e11] p-6">
              <p className="font-mono text-[10px] tracking-[0.2em] text-rose-300">
                DANGER ZONE
              </p>

              <h3 className="mt-4 font-serif text-lg font-semibold text-white">
                Delete project
              </h3>

              <p className="mt-2 text-sm leading-6 text-[#929aaa]">
                Permanently remove this project from your local workspace.
              </p>

              <button
                type="button"
                onClick={() => setShowDelete(true)}
                className="mt-6 w-full rounded-full border border-rose-400/25 px-5 py-3 font-serif text-sm text-rose-300 transition hover:bg-rose-400/10"
              >
                Delete this project
              </button>
            </div>
          </aside>
        </div>

        {/* Delete confirmation modal */}
        {showDelete && (
          <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/75 px-5 backdrop-blur-sm">
            <div className="w-full max-w-md rounded-[22px] border border-white/10 bg-[#11141a] p-7 shadow-2xl">
              <p className="font-mono text-[10px] tracking-[0.2em] text-rose-300">
                CONFIRM DELETION
              </p>

              <h2 className="mt-4 font-serif text-2xl font-semibold text-white">
                Delete this project?
              </h2>

              <p className="mt-3 text-sm leading-6 text-[#929aaa]">
                This will remove "{project.name}" from your local workspace.
                This action cannot be undone.
              </p>

              <div className="mt-8 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
                <button
                  type="button"
                  onClick={() => setShowDelete(false)}
                  className="rounded-full border border-white/10 px-5 py-3 font-serif text-sm text-white transition hover:bg-white/[0.05]"
                >
                  Cancel
                </button>

                <button
                  type="button"
                  onClick={handleDelete}
                  className="rounded-full bg-rose-500 px-5 py-3 font-serif text-sm font-semibold text-white transition hover:bg-rose-400"
                >
                  Delete project
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Footer */}
        <footer className="mt-16 border-t border-white/[0.08] pt-6">
          <p className="font-serif text-xs text-[#687182]">
            AgentCloud â€” Build. Analyze. Deploy. All in one place.
          </p>
        </footer>
      </div>
    </main>
  );
}

export default function ProjectSettingsPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen flex items-center justify-center bg-[#080b14] text-white">
          Loading project settings...
        </div>
      }
    >
      <ProjectSettingsContent />
    </Suspense>
  );
}
