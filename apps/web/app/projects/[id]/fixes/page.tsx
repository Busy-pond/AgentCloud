
"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import Navbar from "@/components/layout/Navbar";

type FixStatus = "Pending" | "Reviewed" | "Applied" | "Rejected";

type Fix = {
  id: number;
  title: string;
  severity: "Critical" | "High" | "Medium";
  file: string;
  description: string;
  before: string;
  after: string;
  explanation: string;
};

type FixRecord = {
  id: number;
  status: FixStatus;
};

const fixes: Fix[] = [
  {
    id: 1,
    title: "Remove hardcoded API secret",
    severity: "Critical",
    file: "src/config/environment.ts",
    description:
      "Move sensitive configuration values out of the source code.",
    before: `const API_SECRET = "your-secret-key";

export const config = {
  secret: API_SECRET,
};`,
    after: `const API_SECRET = process.env.API_SECRET;

export const config = {
  secret: API_SECRET,
};`,
    explanation:
      "The proposed change reads the secret from an environment variable instead of keeping it directly in the repository. Configure API_SECRET in your deployment environment before using this change.",
  },
  {
    id: 2,
    title: "Add request input validation",
    severity: "High",
    file: "src/api/user.ts",
    description:
      "Validate incoming user identifiers before querying the database.",
    before: `const userId = req.query.userId;
const user = await findUser(userId);

return user;`,
    after: `const userId = String(req.query.userId ?? "");

if (!userId.trim()) {
  return res.status(400).json({
    error: "User ID is required",
  });
}

const user = await findUser(userId);
return user;`,
    explanation:
      "This adds a basic validation check before the database lookup. The final implementation should also validate the expected identifier format.",
  },
  {
    id: 3,
    title: "Improve image loading",
    severity: "Medium",
    file: "src/components/Profile.tsx",
    description:
      "Improve image loading behavior for the profile component.",
    before: `<img
  src={profile.avatar}
  alt="Profile"
/>`,
    after: `<img
  src={profile.avatar}
  alt="Profile"
  loading="lazy"
  decoding="async"
/>`,
    explanation:
      "Lazy loading and asynchronous decoding can reduce unnecessary loading work for images that are not immediately visible.",
  },
];

const severityStyles: Record<Fix["severity"], string> = {
  Critical: "border-rose-400/20 bg-rose-400/10 text-rose-300",
  High: "border-orange-400/20 bg-orange-400/10 text-orange-300",
  Medium: "border-amber-400/20 bg-amber-400/10 text-amber-300",
};

const statusStyles: Record<FixStatus, string> = {
  Pending: "border-white/10 bg-white/[0.04] text-[#929aaa]",
  Reviewed: "border-sky-400/20 bg-sky-400/10 text-sky-300",
  Applied: "border-emerald-400/20 bg-emerald-400/10 text-emerald-300",
  Rejected: "border-rose-400/20 bg-rose-400/10 text-rose-300",
};

function SectionLabel({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <p className="font-mono text-[10px] tracking-[0.22em] text-[#899bff]">
      {children}
    </p>
  );
}

function SummaryCard({
  label,
  value,
  description,
}: {
  label: string;
  value: number;
  description: string;
}) {
  return (
    <div className="rounded-2xl border border-white/[0.09] bg-[#0e1014] p-5">
      <p className="font-serif text-sm text-[#929aaa]">{label}</p>
      <p className="mt-4 font-serif text-3xl font-semibold text-white">
        {value}
      </p>
      <p className="mt-2 font-serif text-xs text-[#687182]">
        {description}
      </p>
    </div>
  );
}

function FixesContent() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;

  const [selectedFix, setSelectedFix] = useState(1);
  const [statuses, setStatuses] = useState<FixRecord[]>([]);
  const [showExplanation, setShowExplanation] = useState(true);
  const [showConfirmation, setShowConfirmation] = useState<
    "Applied" | "Rejected" | null
  >(null);
  const [feedback, setFeedback] = useState("");
  const [hydrated, setHydrated] = useState(false);

  const storageKey = `agentcloud-fix-status-${projectId}`;

  useEffect(() => {
    try {
      const saved = localStorage.getItem(storageKey);

      if (saved) {
        const parsed = JSON.parse(saved);

        if (Array.isArray(parsed)) {
          const validStatuses = parsed.filter(
            (record): record is FixRecord =>
              record &&
              typeof record.id === "number" &&
              ["Pending", "Reviewed", "Applied", "Rejected"].includes(
                record.status
              ) &&
              fixes.some((fix) => fix.id === record.id)
          );

          setStatuses(validStatuses);
        }
      }
    } catch {
      setStatuses([]);
    }

    setHydrated(true);
  }, [storageKey]);

  useEffect(() => {
    if (!hydrated) return;

    localStorage.setItem(storageKey, JSON.stringify(statuses));
  }, [statuses, storageKey, hydrated]);

  const currentFix = fixes.find(
    (fix) => fix.id === selectedFix
  )!;

  const currentStatus: FixStatus =
    statuses.find((item) => item.id === selectedFix)?.status ??
    "Pending";

  const counts = useMemo(() => {
    const getStatus = (id: number): FixStatus =>
      statuses.find((item) => item.id === id)?.status ?? "Pending";

    return {
      total: fixes.length,
      applied: fixes.filter((fix) => getStatus(fix.id) === "Applied").length,
      rejected: fixes.filter((fix) => getStatus(fix.id) === "Rejected").length,
      reviewed: fixes.filter(
        (fix) =>
          getStatus(fix.id) === "Reviewed" ||
          getStatus(fix.id) === "Applied"
      ).length,
      pending: fixes.filter(
        (fix) => getStatus(fix.id) === "Pending"
      ).length,
    };
  }, [statuses]);

  function updateStatus(status: FixStatus) {
    setStatuses((previous) => {
      const existing = previous.filter(
        (item) => item.id !== selectedFix
      );

      return [...existing, { id: selectedFix, status }];
    });

    setShowConfirmation(null);

    const messages: Record<FixStatus, string> = {
      Pending: "Fix moved back to pending.",
      Reviewed: "Fix marked as reviewed.",
      Applied: "Fix marked as applied.",
      Rejected: "Fix rejected.",
    };

    setFeedback(messages[status]);
  }

  function handleApply() {
    updateStatus("Applied");
  }

  function handleReject() {
    updateStatus("Rejected");
  }

  function handleReview() {
    updateStatus(
      currentStatus === "Reviewed" ? "Pending" : "Reviewed"
    );
  }

  function resetFix() {
    updateStatus("Pending");
  }

  function selectFix(id: number) {
    setSelectedFix(id);
    setShowConfirmation(null);
    setFeedback("");
    setShowExplanation(true);
  }

  const isFinalized =
    currentStatus === "Applied" || currentStatus === "Rejected";

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#080a0d] text-white">
      <div className="pointer-events-none absolute -left-40 top-40 h-[450px] w-[450px] rounded-full bg-[#102b38]/20 blur-[140px]" />
      <div className="pointer-events-none absolute -right-20 top-[35%] h-[400px] w-[400px] rounded-full bg-[#26346c]/15 blur-[140px]" />

      <div className="relative z-10 mx-auto max-w-[1440px] px-6 pb-20 sm:px-10 lg:px-16">
        <Navbar />

        <div className="mt-7 flex items-center justify-between gap-4">
          <Link
            href={`/projects/${projectId}`}
            className="font-serif text-sm text-[#c3c9d8] transition hover:text-white"
          >
            â† Back to scanner
          </Link>

          <span className="rounded-full border border-white/10 px-4 py-2 font-serif text-xs text-[#929aaa]">
            AI FIXES WORKSPACE
          </span>
        </div>

        {/* Header */}
        <section className="pb-10 pt-16 sm:pt-20">
          <div className="mb-7 inline-flex items-center gap-3 rounded-full border border-white/10 bg-white/[0.035] px-5 py-3 font-serif text-xs tracking-[0.16em] text-[#c3c9d8]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#a5b4fc]" />
            YOUR WORKSPACE
            <span className="text-[#525b70]">/</span>
            AI FIXES
          </div>

          <SectionLabel>REMEDIATION WORKSPACE</SectionLabel>

          <h1
            className="mt-5 text-2xl font-bold uppercase leading-[1.8] text-white sm:text-3xl"
            style={{ fontFamily: "'Press Start 2P', monospace" }}
          >
            FIX YOUR CODE<span className="text-[#a5b4fc]">.</span>
          </h1>

          <p className="mt-6 max-w-2xl font-serif text-base leading-8 text-[#a0a7b5]">
            Review suggested code changes, compare the original and proposed
            versions, and inspect the reasoning before approving a fix.
          </p>
        </section>

        {/* Preview notice */}
        <section className="mb-8 rounded-2xl border border-amber-400/20 bg-amber-400/[0.05] p-5">
          <div className="flex items-start gap-3">
            <span className="mt-0.5 text-amber-300">â—</span>
            <div>
              <p className="font-serif text-sm font-medium text-amber-200">
                Preview mode â€” sample AI suggestions
              </p>
              <p className="mt-2 font-serif text-xs leading-6 text-[#929aaa]">
                These are illustrative fixes for the interface. Apply and
                reject actions update the local review status only. Actual
                repository modifications and pull request creation require
                backend integration.
              </p>
            </div>
          </div>
        </section>

        {/* Summary */}
        <section className="mb-10 grid grid-cols-2 gap-4 lg:grid-cols-4">
          <SummaryCard
            label="Suggested fixes"
            value={counts.total}
            description="Total suggestions"
          />
          <SummaryCard
            label="Applied"
            value={counts.applied}
            description="Marked as applied"
          />
          <SummaryCard
            label="Reviewed"
            value={counts.reviewed}
            description="Reviewed or applied"
          />
          <SummaryCard
            label="Pending"
            value={counts.pending}
            description="Awaiting review"
          />
        </section>

        {/* Additional status summary */}
        <div className="mb-10 flex flex-wrap gap-3">
          <span className="rounded-full border border-emerald-400/20 bg-emerald-400/10 px-4 py-2 font-serif text-xs text-emerald-300">
            {counts.applied} Applied
          </span>
          <span className="rounded-full border border-rose-400/20 bg-rose-400/10 px-4 py-2 font-serif text-xs text-rose-300">
            {counts.rejected} Rejected
          </span>
          <span className="rounded-full border border-sky-400/20 bg-sky-400/10 px-4 py-2 font-serif text-xs text-sky-300">
            {counts.reviewed} Reviewed
          </span>
        </div>

        {/* Main workspace */}
        <section>
          <div className="mb-6">
            <SectionLabel>PROPOSED CHANGES</SectionLabel>
            <h2 className="mt-3 font-serif text-2xl font-semibold">
              Review AI suggestions
            </h2>
          </div>

          <div className="grid gap-5 lg:grid-cols-[330px_1fr]">
            {/* Fix sidebar */}
            <aside className="h-fit overflow-hidden rounded-[22px] border border-white/[0.09] bg-[#0e1014]">
              <div className="border-b border-white/[0.08] p-5">
                <p className="font-mono text-[10px] tracking-wider text-[#899bff]">
                  FIX QUEUE
                </p>
                <p className="mt-2 font-serif text-sm text-[#929aaa]">
                  {fixes.length} suggested changes
                </p>
              </div>

              <div className="p-3">
                {fixes.map((fix) => {
                  const status =
                    statuses.find((item) => item.id === fix.id)?.status ??
                    "Pending";

                  return (
                    <button
                      key={fix.id}
                      onClick={() => selectFix(fix.id)}
                      className={`mb-2 w-full rounded-xl border p-4 text-left transition ${
                        selectedFix === fix.id
                          ? "border-[#899bff]/30 bg-[#899bff]/[0.08]"
                          : "border-transparent hover:border-white/10 hover:bg-white/[0.025]"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-[10px] text-[#737d90]">
                          FIX #{String(fix.id).padStart(2, "0")}
                        </span>
                        <span
                          className={`rounded-full border px-2 py-1 font-serif text-[9px] ${statusStyles[status]}`}
                        >
                          {status}
                        </span>
                      </div>

                      <p className="mt-3 font-serif text-sm font-medium leading-6 text-white">
                        {fix.title}
                      </p>

                      <div className="mt-3 flex items-center justify-between gap-2">
                        <span
                          className={`rounded-full border px-2.5 py-1 font-serif text-[10px] ${severityStyles[fix.severity]}`}
                        >
                          {fix.severity}
                        </span>
                        <span className="text-xs text-[#899bff]">â†’</span>
                      </div>
                    </button>
                  );
                })}
              </div>
            </aside>

            {/* Code review panel */}
            <div className="min-w-0 overflow-hidden rounded-[22px] border border-white/[0.09] bg-[#0e1014]">
              <div className="border-b border-white/[0.08] p-5 sm:p-6">
                <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
                  <div>
                    <p className="font-mono text-[10px] tracking-wider text-[#899bff]">
                      SELECTED SUGGESTION
                    </p>
                    <h3 className="mt-3 font-serif text-xl font-semibold">
                      {currentFix.title}
                    </h3>
                    <p className="mt-2 break-all font-mono text-[10px] text-[#8992a2]">
                      {currentFix.file}
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`w-fit rounded-full border px-3 py-1.5 font-serif text-[10px] ${severityStyles[currentFix.severity]}`}
                    >
                      {currentFix.severity} severity
                    </span>
                    <span
                      className={`w-fit rounded-full border px-3 py-1.5 font-serif text-[10px] ${statusStyles[currentStatus]}`}
                    >
                      {currentStatus}
                    </span>
                  </div>
                </div>

                <p className="mt-5 font-serif text-sm leading-7 text-[#929aaa]">
                  {currentFix.description}
                </p>
              </div>

              {/* Diff heading */}
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.08] px-5 py-4 sm:px-6">
                <p className="font-mono text-[10px] tracking-wider text-[#899bff]">
                  CODE COMPARISON
                </p>
                <span className="font-serif text-[10px] text-[#737d90]">
                  Original vs Proposed
                </span>
              </div>

              <div className="grid xl:grid-cols-2">
                {/* Original */}
                <div className="min-w-0 border-b border-white/[0.08] xl:border-b-0 xl:border-r">
                  <div className="flex items-center gap-2 border-b border-white/[0.06] px-5 py-3">
                    <span className="h-2 w-2 rounded-full bg-rose-400" />
                    <p className="font-mono text-[10px] tracking-wider text-[#929aaa]">
                      ORIGINAL CODE
                    </p>
                  </div>
                  <pre className="min-h-[220px] overflow-x-auto p-5 font-mono text-xs leading-7 text-rose-200/80">
                    <code>{currentFix.before}</code>
                  </pre>
                </div>

                {/* Proposed */}
                <div className="min-w-0">
                  <div className="flex items-center gap-2 border-b border-white/[0.06] px-5 py-3">
                    <span className="h-2 w-2 rounded-full bg-emerald-400" />
                    <p className="font-mono text-[10px] tracking-wider text-[#929aaa]">
                      PROPOSED CODE
                    </p>
                  </div>
                  <pre className="min-h-[220px] overflow-x-auto p-5 font-mono text-xs leading-7 text-emerald-200/90">
                    <code>{currentFix.after}</code>
                  </pre>
                </div>
              </div>

              {/* Explanation */}
              <div className="border-t border-white/[0.08] p-5 sm:p-6">
                <button
                  onClick={() => setShowExplanation(!showExplanation)}
                  className="flex w-full items-center justify-between text-left"
                >
                  <span className="font-mono text-[10px] tracking-wider text-[#a5b4fc]">
                    AI EXPLANATION
                  </span>
                  <span className="text-[#929aaa]">
                    {showExplanation ? "âˆ’" : "+"}
                  </span>
                </button>

                {showExplanation && (
                  <p className="mt-4 font-serif text-sm leading-7 text-[#a0a7b5]">
                    {currentFix.explanation}
                  </p>
                )}
              </div>

              {/* Feedback */}
              {feedback && (
                <div className="border-t border-white/[0.08] px-5 py-3 sm:px-6">
                  <p className="font-serif text-xs text-emerald-300">
                    âœ“ {feedback}
                  </p>
                </div>
              )}

              {/* Action buttons */}
              <div className="border-t border-white/[0.08] bg-white/[0.015] p-5 sm:p-6">
                <p className="mb-4 font-mono text-[10px] tracking-wider text-[#899bff]">
                  REVIEW ACTIONS
                </p>

                {showConfirmation ? (
                  <div className="rounded-xl border border-white/10 bg-[#080a0d] p-5">
                    <p className="font-serif text-sm text-white">
                      {showConfirmation === "Applied"
                        ? "Mark this fix as applied?"
                        : "Reject this suggested fix?"}
                    </p>
                    <p className="mt-2 font-serif text-xs leading-6 text-[#929aaa]">
                      {showConfirmation === "Applied"
                        ? "This updates the fix status in your local workspace. It will not modify the GitHub repository."
                        : "This will mark the suggestion as rejected. You can reopen it later."}
                    </p>

                    <div className="mt-5 flex flex-wrap gap-3">
                      <button
                        onClick={() => setShowConfirmation(null)}
                        className="rounded-full border border-white/15 px-5 py-3 font-serif text-xs text-white transition hover:bg-white/[0.05]"
                      >
                        Cancel
                      </button>

                      <button
                        onClick={
                          showConfirmation === "Applied"
                            ? handleApply
                            : handleReject
                        }
                        className={`rounded-full px-5 py-3 font-serif text-xs font-semibold transition ${
                          showConfirmation === "Applied"
                            ? "bg-emerald-400 text-black hover:bg-emerald-300"
                            : "bg-rose-400 text-black hover:bg-rose-300"
                        }`}
                      >
                        Confirm{" "}
                        {showConfirmation === "Applied" ? "Apply" : "Reject"}
                      </button>
                    </div>
                  </div>
                ) : isFinalized ? (
                  <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                    <div>
                      <p className="font-serif text-sm text-white">
                        {currentStatus === "Applied"
                          ? "âœ“ Fix marked as applied"
                          : "Fix rejected"}
                      </p>
                      <p className="mt-1 font-serif text-xs text-[#737d90]">
                        You can reopen this suggestion to change its status.
                      </p>
                    </div>

                    <button
                      onClick={resetFix}
                      className="rounded-full border border-white/15 px-6 py-3 font-serif text-xs text-white transition hover:bg-white/[0.05]"
                    >
                      Reopen fix â†»
                    </button>
                  </div>
                ) : (
                  <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                    <div>
                      <p className="font-serif text-xs text-[#737d90]">
                        {currentStatus === "Reviewed"
                          ? "You have reviewed this suggestion."
                          : "Review the proposed changes before proceeding."}
                      </p>
                    </div>

                    <div className="flex flex-wrap gap-2">
                      <button
                        onClick={() => setShowConfirmation("Rejected")}
                        className="rounded-full border border-rose-400/25 px-5 py-3 font-serif text-xs text-rose-300 transition hover:bg-rose-400/10"
                      >
                        Reject
                      </button>

                      <button
                        onClick={handleReview}
                        className="rounded-full border border-sky-400/25 px-5 py-3 font-serif text-xs text-sky-300 transition hover:bg-sky-400/10"
                      >
                        {currentStatus === "Reviewed"
                          ? "Undo review"
                          : "Mark reviewed"}
                      </button>

                      <button
                        onClick={() => setShowConfirmation("Applied")}
                        className="rounded-full bg-white px-6 py-3 font-serif text-xs font-semibold text-black transition hover:bg-[#dce3ff]"
                      >
                        Apply Fix âœ“
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </section>

        {/* Bottom workflow */}
        <section className="mt-12 rounded-[22px] border border-[#899bff]/20 bg-gradient-to-br from-[#111522] to-[#0e1014] p-6 sm:p-8">
          <SectionLabel>AFTER REVIEW</SectionLabel>

          <h2 className="mt-3 font-serif text-2xl font-semibold">
            Ready for the next stage?
          </h2>

          <p className="mt-3 max-w-2xl font-serif text-sm leading-7 text-[#929aaa]">
            Once the suggested changes have been reviewed, the next stage will
            prepare the project for deployment and sandbox monitoring.
          </p>

          <div className="mt-7 flex flex-wrap gap-3">
            <Link
              href={`/projects/${projectId}`}
              className="rounded-full border border-white/15 px-6 py-3 font-serif text-xs text-white transition hover:bg-white/[0.05]"
            >
              Back to scanner
            </Link>

            <Link
              href={`/projects/${projectId}/deploy`}
              className="rounded-full bg-white px-6 py-3 font-serif text-xs font-semibold text-black transition hover:bg-[#dce3ff]"
            >
              Continue to deployment â†—
            </Link>
          </div>
        </section>

        <footer className="mt-16 border-t border-white/[0.08] pt-6">
          <p className="font-serif text-xs text-[#687182]">
            AgentCloud â€” Build. Analyze. Deploy. All in one place.
          </p>
        </footer>
      </div>
    </main>
  );
}

export default function FixesPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen flex items-center justify-center bg-[#080b14] text-white">
          Loading AI fixes...
        </div>
      }
    >
      <FixesContent />
    </Suspense>
  );
}
