"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { authApi } from "@/lib/api/authApi";
import { ArrowRight, Sparkles, Loader2, AlertCircle } from "lucide-react";

export default function SignupPage() {
  const router = useRouter();

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setMessage("");

    if (!name.trim()) {
      setError("Please enter your name or username.");
      return;
    }

    if (!email.trim()) {
      setError("Please enter a valid email address.");
      return;
    }

    if (password.length < 6) {
      setError("Password must contain at least 6 characters.");
      return;
    }

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setLoading(true);

    try {
      const username =
        name.trim().toLowerCase().replace(/[^a-z0-9_]/g, "_").slice(0, 30) ||
        email.split("@")[0];

      await authApi.register({
        email,
        username: username.length >= 3 ? username : `${username}123`,
        password,
      });

      setMessage("Account created successfully! Entering workspace...");
      setTimeout(() => {
        router.push("/projects");
      }, 500);
    } catch (err: unknown) {
      const errMsg = err instanceof Error ? err.message : "Account registration failed.";
      setError(errMsg);
    } finally {
      setLoading(false);
    }
  }

  function handleGuestAccess() {
    authApi.loginGuest();
    router.push("/projects");
  }

  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[#080a0d] px-5 py-12 text-white">
      {/* Ambient background */}
      <div className="pointer-events-none absolute -left-40 top-10 h-[450px] w-[450px] rounded-full bg-[#102b38]/25 blur-[140px]" />
      <div className="pointer-events-none absolute -right-32 bottom-0 h-[450px] w-[450px] rounded-full bg-[#26346c]/20 blur-[140px]" />

      <div className="relative z-10 w-full max-w-[1100px]">
        {/* Logo */}
        <div className="mb-10 flex justify-center">
          <Link href="/" className="flex items-center gap-3">
            <span className="flex h-11 w-11 items-center justify-center rounded-xl border border-white/10 bg-white/[0.04] text-xl text-[#a5b4fc]">
              ◈
            </span>
            <span className="font-serif text-2xl font-bold tracking-tight">
              Agent<span className="text-[#a5b4fc]">Cloud</span>
            </span>
          </Link>
        </div>

        {/* Signup container */}
        <div className="grid overflow-hidden rounded-[28px] border border-white/[0.09] bg-[#0e1014]/95 shadow-2xl lg:grid-cols-2">
          {/* Left panel */}
          <section className="relative flex min-h-[560px] flex-col justify-between overflow-hidden border-b border-white/[0.08] p-8 sm:p-12 lg:border-b-0 lg:border-r">
            <div className="pointer-events-none absolute -right-20 top-20 h-64 w-64 rounded-full bg-[#536dfe]/10 blur-[100px]" />

            <div className="relative">
              <div className="inline-flex items-center gap-3 rounded-full border border-white/10 bg-white/[0.035] px-4 py-2.5 font-serif text-xs tracking-[0.14em] text-[#c3c9d8]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#a5b4fc]" />
                BUILD / ANALYZE / DEPLOY
              </div>

              <h1
                className="mt-12 text-xl font-bold uppercase leading-[1.9] sm:text-2xl"
                style={{ fontFamily: "'Press Start 2P', monospace" }}
              >
                START
                <br />
                <span className="text-[#a5b4fc]">BUILDING.</span>
              </h1>

              <p className="mt-7 max-w-sm font-serif text-base leading-8 text-[#a0a7b5]">
                Create your workspace and bring your repositories,
                code analysis, and development workflow together.
              </p>
            </div>

            <div className="relative mt-16">
              <div className="mb-5 h-px w-full bg-white/[0.08]" />

              <div className="flex flex-wrap gap-x-6 gap-y-3 font-serif text-xs text-[#8992a2]">
                <span>✓ Connect repositories</span>
                <span>✓ Analyze code</span>
                <span>✓ Manage deployments</span>
              </div>
            </div>
          </section>

          {/* Right panel */}
          <section className="flex flex-col justify-center p-8 sm:p-12">
            <div className="mb-7">
              <p className="font-mono text-[10px] tracking-[0.22em] text-[#899bff]">
                CREATE YOUR ACCOUNT
              </p>

              <h2 className="mt-3 font-serif text-3xl font-semibold text-white">
                Get started
              </h2>

              <p className="mt-2 font-serif text-sm text-[#929aaa]">
                Set up your account to enter AgentCloud.
              </p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-4">
              {/* Error Alert */}
              {error && (
                <div className="rounded-xl border border-rose-500/30 bg-rose-950/20 p-3.5 text-xs text-rose-300 flex items-start gap-2.5">
                  <AlertCircle className="h-4 w-4 shrink-0 text-rose-400 mt-0.5" />
                  <div className="space-y-1">
                    <p>{error}</p>
                    <button
                      type="button"
                      onClick={handleGuestAccess}
                      className="font-semibold text-cyan-300 underline underline-offset-2 hover:text-white"
                    >
                      Bypass and continue in Guest / Demo mode →
                    </button>
                  </div>
                </div>
              )}

              {/* Success Message */}
              {message && (
                <p className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 p-3 text-xs text-emerald-300">
                  {message}
                </p>
              )}

              {/* Name */}
              <div>
                <label
                  htmlFor="name"
                  className="font-serif text-sm text-[#dce0e9]"
                >
                  Full name / Username
                </label>

                <input
                  id="name"
                  type="text"
                  autoComplete="name"
                  required
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  placeholder="e.g. Alex Dev"
                  className="mt-1.5 w-full rounded-xl border border-white/[0.10] bg-[#090c11] px-4 py-3 font-serif text-sm text-white outline-none transition placeholder:text-[#596273] focus:border-[#899bff]/60 focus:bg-[#10141c]"
                />
              </div>

              {/* Email */}
              <div>
                <label
                  htmlFor="email"
                  className="font-serif text-sm text-[#dce0e9]"
                >
                  Email address
                </label>

                <input
                  id="email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="you@example.com"
                  className="mt-1.5 w-full rounded-xl border border-white/[0.10] bg-[#090c11] px-4 py-3 font-serif text-sm text-white outline-none transition placeholder:text-[#596273] focus:border-[#899bff]/60 focus:bg-[#10141c]"
                />
              </div>

              {/* Password */}
              <div>
                <label
                  htmlFor="password"
                  className="font-serif text-sm text-[#dce0e9]"
                >
                  Password
                </label>

                <div className="relative mt-1.5">
                  <input
                    id="password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="new-password"
                    required
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    placeholder="Create a password (min. 6 characters)"
                    className="w-full rounded-xl border border-white/[0.10] bg-[#090c11] px-4 py-3 pr-20 font-serif text-sm text-white outline-none transition placeholder:text-[#596273] focus:border-[#899bff]/60 focus:bg-[#10141c]"
                  />

                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-4 top-1/2 -translate-y-1/2 font-serif text-xs text-[#a5b4fc] transition hover:text-white"
                  >
                    {showPassword ? "Hide" : "Show"}
                  </button>
                </div>
              </div>

              {/* Confirm Password */}
              <div>
                <label
                  htmlFor="confirmPassword"
                  className="font-serif text-sm text-[#dce0e9]"
                >
                  Confirm password
                </label>

                <input
                  id="confirmPassword"
                  type={showPassword ? "text" : "password"}
                  autoComplete="new-password"
                  required
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  placeholder="Repeat your password"
                  className="mt-1.5 w-full rounded-xl border border-white/[0.10] bg-[#090c11] px-4 py-3 font-serif text-sm text-white outline-none transition placeholder:text-[#596273] focus:border-[#899bff]/60 focus:bg-[#10141c]"
                />
              </div>

              {/* Submit */}
              <button
                type="submit"
                disabled={loading}
                className="mt-2 flex w-full items-center justify-center gap-2 rounded-xl bg-white px-6 py-3.5 font-serif text-sm font-semibold text-black transition hover:bg-[#dce3ff] disabled:opacity-50"
              >
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin text-black" />
                    <span>Creating account...</span>
                  </>
                ) : (
                  <>
                    <span>Create workspace account</span>
                    <ArrowRight className="h-4 w-4" />
                  </>
                )}
              </button>

              {/* Guest / Demo Mode Button */}
              <button
                type="button"
                onClick={handleGuestAccess}
                className="flex w-full items-center justify-center gap-2 rounded-xl border border-white/10 bg-white/[0.04] px-6 py-3 font-serif text-xs font-medium text-gray-300 transition hover:bg-white/[0.08] hover:text-white"
              >
                <Sparkles className="h-3.5 w-3.5 text-cyan-400" />
                <span>Instant Access (Guest / Demo Mode)</span>
              </button>
            </form>

            {/* Login link */}
            <p className="mt-5 text-center font-serif text-sm text-[#929aaa]">
              Already have an account?{" "}
              <Link
                href="/login"
                className="font-semibold text-[#a5b4fc] transition hover:text-white"
              >
                Log in
              </Link>
            </p>

            <div className="mt-5 flex items-center justify-center gap-2">
              <span className="h-px flex-1 bg-white/[0.08]" />
              <span className="font-mono text-[9px] tracking-widest text-[#596273]">
                AGENTCLOUD
              </span>
              <span className="h-px flex-1 bg-white/[0.08]" />
            </div>

            <Link
              href="/"
              className="mt-4 text-center font-serif text-xs text-[#737d90] transition hover:text-white"
            >
              ← Back to home
            </Link>
          </section>
        </div>

        <p className="mt-7 text-center font-serif text-xs text-[#596273]">
          Build. Analyze. Deploy. All in one place.
        </p>
      </div>
    </main>
  );
}
