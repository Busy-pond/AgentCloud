"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { authApi } from "@/lib/api/authApi";
import { ArrowRight, Sparkles, Loader2, AlertCircle } from "lucide-react";

export default function LoginPage() {
  const router = useRouter();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setMessage("");

    if (!email.trim() || !password) {
      setError("Please enter both email and password.");
      return;
    }

    setLoading(true);

    try {
      await authApi.login({ email, password });
      setMessage("Authentication successful! Redirecting to workspace...");
      setTimeout(() => {
        router.push("/projects");
      }, 500);
    } catch (err: unknown) {
      const errMsg = err instanceof Error ? err.message : "Authentication failed.";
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

        {/* Login container */}
        <div className="grid overflow-hidden rounded-[28px] border border-white/[0.09] bg-[#0e1014]/95 shadow-2xl lg:grid-cols-2">
          {/* Left panel */}
          <section className="relative flex min-h-[520px] flex-col justify-between overflow-hidden border-b border-white/[0.08] p-8 sm:p-12 lg:border-b-0 lg:border-r">
            <div className="pointer-events-none absolute -right-20 top-20 h-64 w-64 rounded-full bg-[#536dfe]/10 blur-[100px]" />

            <div className="relative">
              <div className="inline-flex items-center gap-3 rounded-full border border-white/10 bg-white/[0.035] px-4 py-2.5 font-serif text-xs tracking-[0.14em] text-[#c3c9d8]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#a5b4fc]" />
                YOUR DEVELOPMENT WORKSPACE
              </div>

              <h1
                className="mt-12 text-xl font-bold uppercase leading-[1.9] sm:text-2xl"
                style={{ fontFamily: "'Press Start 2P', monospace" }}
              >
                WELCOME
                <br />
                <span className="text-[#a5b4fc]">BACK.</span>
              </h1>

              <p className="mt-7 max-w-sm font-serif text-base leading-8 text-[#a0a7b5]">
                Pick up where you left off. Your repositories,
                code analysis, and deployment workspace are waiting.
              </p>
            </div>

            <div className="relative mt-16">
              <div className="mb-5 h-px w-full bg-white/[0.08]" />

              <div className="flex flex-wrap gap-x-6 gap-y-3 font-serif text-xs text-[#8992a2]">
                <span>✓ Code analysis</span>
                <span>✓ AI-assisted fixes</span>
                <span>✓ Deployment workflow</span>
              </div>
            </div>
          </section>

          {/* Right panel */}
          <section className="flex flex-col justify-center p-8 sm:p-12">
            <div className="mb-8">
              <p className="font-mono text-[10px] tracking-[0.22em] text-[#899bff]">
                ACCOUNT ACCESS
              </p>

              <h2 className="mt-3 font-serif text-3xl font-semibold text-white">
                Log in
              </h2>

              <p className="mt-2 font-serif text-sm text-[#929aaa]">
                Enter your details to access your workspace.
              </p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-5">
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
                  className="mt-2 w-full rounded-xl border border-white/[0.10] bg-[#090c11] px-4 py-3.5 font-serif text-sm text-white outline-none transition placeholder:text-[#596273] focus:border-[#899bff]/60 focus:bg-[#10141c]"
                />
              </div>

              {/* Password */}
              <div>
                <div className="flex items-center justify-between gap-3">
                  <label
                    htmlFor="password"
                    className="font-serif text-sm text-[#dce0e9]"
                  >
                    Password
                  </label>

                  <Link
                    href="/forgot-password"
                    className="font-serif text-xs text-[#737d90] transition hover:text-[#a5b4fc]"
                  >
                    Forgot password?
                  </Link>
                </div>

                <div className="relative mt-2">
                  <input
                    id="password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="current-password"
                    required
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    placeholder="Enter your password"
                    className="w-full rounded-xl border border-white/[0.10] bg-[#090c11] px-4 py-3.5 pr-20 font-serif text-sm text-white outline-none transition placeholder:text-[#596273] focus:border-[#899bff]/60 focus:bg-[#10141c]"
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

              {/* Submit */}
              <button
                type="submit"
                disabled={loading}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-white px-6 py-3.5 font-serif text-sm font-semibold text-black transition hover:bg-[#dce3ff] disabled:opacity-50"
              >
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin text-black" />
                    <span>Authenticating...</span>
                  </>
                ) : (
                  <>
                    <span>Continue to workspace</span>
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

            {/* Signup link */}
            <p className="mt-6 text-center font-serif text-sm text-[#929aaa]">
              Don't have an account?{" "}
              <Link
                href="/signup"
                className="font-semibold text-[#a5b4fc] transition hover:text-white"
              >
                Sign up
              </Link>
            </p>

            <div className="mt-6 flex items-center justify-center gap-2">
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
