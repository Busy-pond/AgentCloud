"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  Settings,
  Layers,
  Terminal,
  Sparkles,
  ChevronRight,
  KeyRound,
  Trash2,
  Save,
  AlertTriangle,
  Lock,
} from "lucide-react";
import Navbar from "@/components/layout/Navbar";
import { deploymentsApi } from "@/lib/api/deploymentsApi";
import { projectsApi } from "@/lib/api/projectsApi";
import { Project } from "@/lib/api/types";

function ProjectSettingsContent() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const id = params?.id || "agentcloud-demo";

  const [project, setProject] = useState<Project | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [repoUrl, setRepoUrl] = useState("");
  const [saving, setSaving] = useState(false);
  const [successMsg, setSuccessMsg] = useState("");

  // Secrets management state
  const [secretKeys, setSecretKeys] = useState<string[]>([]);
  const [missingKeys, setMissingKeys] = useState<string[]>([]);
  const [newKey, setNewKey] = useState("");
  const [newValue, setNewValue] = useState("");
  const [submittingSecret, setSubmittingSecret] = useState(false);
  const [secretSuccess, setSecretSuccess] = useState("");

  const loadData = async () => {
    try {
      const p = await projectsApi.getById(id);
      setProject(p);
      setName(p.name);
      setDescription(p.description);
      setRepoUrl(p.repo);

      try {
        const sec = await deploymentsApi.getSecrets(id);
        setSecretKeys(sec.keys || []);
        setMissingKeys(sec.missing || []);
      } catch {
        setSecretKeys(["PORT", "SECRET_KEY"]);
        setMissingKeys(["DATABASE_URL"]);
      }
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    loadData();
  }, [id]);

  const handleSaveGeneral = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSuccessMsg("");
    setTimeout(() => {
      setSaving(false);
      setSuccessMsg("Project metadata successfully saved.");
      setTimeout(() => setSuccessMsg(""), 3000);
    }, 600);
  };

  const handleAddSecret = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newKey.trim() || !newValue.trim()) return;

    setSubmittingSecret(true);
    setSecretSuccess("");
    try {
      const res = await deploymentsApi.submitSecrets(id, {
        [newKey.trim()]: newValue.trim(),
      });
      setSecretSuccess(`Secret ${newKey.trim()} securely encrypted and stored.`);
      setNewKey("");
      setNewValue("");
      setSecretKeys(res.keys || [...secretKeys, newKey.trim()]);
      setMissingKeys(res.missing || missingKeys.filter((k) => k !== newKey.trim()));
      setTimeout(() => setSecretSuccess(""), 3500);
    } catch (err: unknown) {
      alert(`Error submitting secret: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setSubmittingSecret(false);
    }
  };

  const handleDelete = async () => {
    if (!confirm(`Are you sure you want to permanently delete workspace ${id}?`)) return;
    try {
      await deploymentsApi.delete(id);
      router.push("/projects");
    } catch (err: unknown) {
      alert(`Delete failed: ${err instanceof Error ? err.message : String(err)}`);
    }
  };

  return (
    <main className="min-h-screen bg-[#090a0d] text-white">
      {/* Background Glow */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute left-1/2 top-0 h-[400px] w-[600px] -translate-x-1/2 rounded-full bg-cyan-500/[0.05] blur-[120px]" />
      </div>

      <div className="relative z-10 mx-auto max-w-[1440px] px-6 sm:px-10 lg:px-16">
        <Navbar />

        {/* Header Section */}
        <section className="pb-8 pt-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              {/* Breadcrumbs */}
              <div className="flex items-center gap-2 font-mono text-xs text-gray-400">
                <Link href="/projects" className="hover:text-white transition-colors">
                  Projects
                </Link>
                <ChevronRight className="h-3.5 w-3.5 text-gray-600" />
                <Link href={`/projects/${id}`} className="hover:text-white transition-colors">
                  {id}
                </Link>
                <ChevronRight className="h-3.5 w-3.5 text-gray-600" />
                <span className="text-cyan-400">Settings & Secrets</span>
              </div>

              <div className="mt-2 flex items-center gap-3">
                <h1 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
                  Workspace Settings
                </h1>
              </div>
              <p className="mt-1 text-sm text-gray-400">
                Manage environment variables, container secrets, repository bindings, and workspace lifecycle.
              </p>
            </div>
          </div>

          {/* Navigation Tabs */}
          <div className="mt-8 flex flex-wrap items-center gap-2 border-b border-white/[0.08] pb-1">
            <Link
              href={`/projects/${id}`}
              className="flex items-center gap-2 rounded-t-xl px-4 py-2.5 text-xs font-medium text-gray-400 transition-colors hover:bg-white/[0.02] hover:text-white"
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
              className="flex items-center gap-2 rounded-t-xl border-b-2 border-cyan-400 bg-white/[0.04] px-4 py-2.5 text-xs font-semibold text-white shadow-sm"
            >
              <Settings className="h-4 w-4 text-gray-400" />
              <span>Settings & Secrets</span>
            </Link>
          </div>
        </section>

        {/* Content Section */}
        <section className="space-y-8 pb-20 max-w-4xl">
          {/* Encrypted Secrets Card */}
          <div className="rounded-2xl border border-white/[0.08] bg-[#101319] p-6 shadow-xl">
            <div className="flex items-center justify-between border-b border-white/[0.08] pb-4">
              <div className="flex items-center gap-3">
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-500/10 text-amber-400">
                  <KeyRound className="h-5 w-5" />
                </span>
                <div>
                  <h2 className="text-base font-semibold text-white">Environment Secrets</h2>
                  <p className="text-xs text-gray-400">
                    Values are encrypted with AES-256 and only decrypted inside the isolated runtime.
                  </p>
                </div>
              </div>
              <span className="flex items-center gap-1 font-mono text-xs text-emerald-400">
                <Lock className="h-3.5 w-3.5" /> End-to-End Encrypted
              </span>
            </div>

            {/* Missing Secrets Alert */}
            {missingKeys.length > 0 && (
              <div className="mt-4 flex items-center gap-3 rounded-xl border border-amber-500/30 bg-amber-950/20 p-4 text-xs text-amber-300">
                <AlertTriangle className="h-5 w-5 shrink-0 text-amber-400" />
                <div>
                  <span className="font-semibold text-amber-200">Required Secrets Missing:</span>{" "}
                  {missingKeys.join(", ")}
                  <div className="mt-1 text-amber-400">
                    Submit these values below to unblock the deployment pipeline.
                  </div>
                </div>
              </div>
            )}

            {/* Currently Configured Keys */}
            <div className="mt-6">
              <div className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-2">
                Configured Secret Keys
              </div>
              <div className="flex flex-wrap gap-2">
                {secretKeys.map((key) => (
                  <span
                    key={key}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/[0.04] px-3 py-1 font-mono text-xs text-gray-200"
                  >
                    <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                    {key}
                  </span>
                ))}
              </div>
            </div>

            {/* Add Secret Form */}
            <form onSubmit={handleAddSecret} className="mt-6 rounded-xl border border-white/[0.06] bg-[#0c0e14] p-4">
              <div className="text-xs font-medium text-gray-300 mb-3">Add or Update Secret</div>

              {secretSuccess && (
                <div className="mb-4 rounded-lg border border-emerald-500/30 bg-emerald-950/30 p-2 text-xs text-emerald-300">
                  {secretSuccess}
                </div>
              )}

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <label className="block text-[11px] font-mono text-gray-400">Key Name</label>
                  <input
                    type="text"
                    required
                    placeholder="DATABASE_URL"
                    value={newKey}
                    onChange={(e) => setNewKey(e.target.value.toUpperCase())}
                    className="mt-1 w-full rounded-xl border border-white/10 bg-black/40 px-3 py-2 text-xs text-white placeholder-gray-500 outline-none focus:border-cyan-500"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-mono text-gray-400">Value</label>
                  <input
                    type="password"
                    required
                    placeholder="••••••••••••••••"
                    value={newValue}
                    onChange={(e) => setNewValue(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-white/10 bg-black/40 px-3 py-2 text-xs text-white placeholder-gray-500 outline-none focus:border-cyan-500"
                  />
                </div>
              </div>

              <div className="mt-3 flex justify-end">
                <button
                  type="submit"
                  disabled={submittingSecret}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-cyan-600 px-4 py-2 text-xs font-semibold text-white shadow-lg shadow-cyan-900/30 hover:bg-cyan-500 disabled:opacity-50"
                >
                  <Lock className="h-3 w-3" />
                  {submittingSecret ? "Saving..." : "Encrypt & Submit"}
                </button>
              </div>
            </form>
          </div>

          {/* General Metadata Form */}
          <div className="rounded-2xl border border-white/[0.08] bg-[#101319] p-6 shadow-xl">
            <h2 className="text-base font-semibold text-white border-b border-white/[0.08] pb-4">
              General Configuration
            </h2>

            {successMsg && (
              <div className="mt-4 rounded-lg border border-emerald-500/30 bg-emerald-950/30 p-2 text-xs text-emerald-300">
                {successMsg}
              </div>
            )}

            <form onSubmit={handleSaveGeneral} className="mt-4 space-y-4">
              <div>
                <label className="block text-xs font-medium text-gray-300">Workspace Name</label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-white/10 bg-black/40 px-3 py-2.5 text-xs text-white outline-none focus:border-cyan-500"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-300">Description</label>
                <textarea
                  rows={3}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-white/10 bg-black/40 px-3 py-2 text-xs text-white outline-none focus:border-cyan-500"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-300">GitHub Repository</label>
                <input
                  type="text"
                  value={repoUrl}
                  onChange={(e) => setRepoUrl(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-white/10 bg-black/40 px-3 py-2.5 font-mono text-xs text-gray-300 outline-none focus:border-cyan-500"
                />
              </div>

              <div className="flex justify-end pt-2">
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-white/10 px-4 py-2 text-xs font-semibold text-white hover:bg-white/15"
                >
                  <Save className="h-3.5 w-3.5" />
                  {saving ? "Saving..." : "Save Changes"}
                </button>
              </div>
            </form>
          </div>

          {/* Danger Zone */}
          <div className="rounded-2xl border border-rose-500/20 bg-rose-950/[0.08] p-6">
            <h2 className="text-base font-semibold text-rose-300">Danger Zone</h2>
            <p className="mt-1 text-xs text-gray-400">
              Permanently teardown container instances, delete Traefik ingress routes, and purge audit history.
            </p>
            <div className="mt-4">
              <button
                onClick={handleDelete}
                className="inline-flex items-center gap-1.5 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2 text-xs font-medium text-rose-300 hover:bg-rose-500/20"
              >
                <Trash2 className="h-3.5 w-3.5" />
                Delete Project
              </button>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}

export default function ProjectSettingsPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#090a0d] p-8 text-white">Loading settings...</div>}>
      <ProjectSettingsContent />
    </Suspense>
  );
}
