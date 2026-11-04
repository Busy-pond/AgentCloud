"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { ArrowRight, Check, Eye, EyeOff, ShieldCheck, Terminal, Sparkles } from "lucide-react";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setTimeout(() => {
      setMessage("Login credentials accepted. Redirecting to projects workspace...");
      setLoading(false);
      // Client-side redirection to dashboard
      window.location.href = "/projects";
    }, 700);
  }

  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[#08090d] px-5 py-12 text-zinc-100 selection:bg-cyan-500/20 selection:text-cyan-200">
      {/* Ambient background glows */}
      <div className="pointer-events-none absolute -left-40 top-1/4 h-[480px] w-[480px] rounded-full bg-cyan-500/[0.08] blur-[140px]" />
      <div className="pointer-events-none absolute -right-32 bottom-1/4 h-[480px] w-[480px] rounded-full bg-indigo-500/[0.08] blur-[140px]" />

      <div className="relative z-10 w-full max-w-[1060px]">
        {/* Brand Logo Header */}
        <div className="mb-8 flex justify-center">
          <Link
            href="/"
            className="group inline-flex items-center gap-3 rounded-xl border border-zinc-800/80 bg-[#0e1014]/80 px-4 py-2 backdrop-blur-md transition-all hover:border-zinc-700 hover:bg-[#13161c]"
          >
            <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-cyan-500/30 bg-cyan-500/10 text-cyan-400 font-mono text-sm font-bold">
              ◈
            </span>
            <span className="font-heading text-lg font-bold tracking-tight text-white">
              Agent<span className="text-cyan-400">Cloud</span>
            </span>
          </Link>
        </div>

        {/* Dual-Column Auth Container */}
        <div className="grid overflow-hidden rounded-2xl border border-zinc-800/80 bg-[#0c0e12]/95 shadow-2xl backdrop-blur-xl lg:grid-cols-2">
          {/* Left Panel: Value Proposition & Brand Identity */}
          <section className="relative flex min-h-[500px] flex-col justify-between border-b border-zinc-800/80 p-8 sm:p-12 lg:border-b-0 lg:border-r">
            <div className="pointer-events-none absolute -right-16 top-16 h-56 w-56 rounded-full bg-cyan-500/[0.06] blur-[90px]" />

            <div>
              <div className="inline-flex items-center gap-2.5 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-3.5 py-1.5 font-mono text-xs uppercase tracking-wider text-cyan-300">
                <span className="h-1.5 w-1.5 rounded-full bg-cyan-400 shadow-[0_0_8px_#22d3ee]" />
                Your Development Workspace
              </div>

              <h1 className="mt-8 font-heading text-3xl font-extrabold tracking-tight text-white sm:text-4xl">
                WELCOME <br />
                <span className="text-cyan-400">BACK.</span>
              </h1>

              <p className="mt-5 max-w-sm text-sm leading-relaxed text-zinc-400">
                Pick up where you left off. Your repositories, AST code analysis,
                and autonomous deployment sandboxes are waiting.
              </p>
            </div>

            <div className="mt-12 space-y-4">
              <div className="h-px w-full bg-zinc-800/80" />

              <div className="flex flex-wrap items-center gap-x-6 gap-y-2.5 font-mono text-xs text-zinc-400">
                <span className="inline-flex items-center gap-1.5 text-zinc-300">
                  <Check className="h-3.5 w-3.5 text-cyan-400" /> AST Scan Analysis
                </span>
                <span className="inline-flex items-center gap-1.5 text-zinc-300">
                  <Check className="h-3.5 w-3.5 text-cyan-400" /> AI-Assisted Fixes
                </span>
                <span className="inline-flex items-center gap-1.5 text-zinc-300">
                  <Check className="h-3.5 w-3.5 text-cyan-400" /> Sealed Ingress
                </span>
              </div>
            </div>
          </section>

          {/* Right Panel: High-Contrast Auth Form */}
          <section className="flex flex-col justify-center p-8 sm:p-12 bg-[#090b0e]/60">
            <div className="mb-8">
              <p className="font-mono text-xs uppercase tracking-wider text-cyan-400">
                Account Access
              </p>
              <h2 className="mt-2 font-heading text-2xl font-bold tracking-tight text-white sm:text-3xl">
                Log in
              </h2>
              <p className="mt-1.5 text-xs text-zinc-400">
                Enter your credentials to access your control center.
              </p>
            </div>

            {message && (
              <div className="mb-6 rounded-xl border border-cyan-500/30 bg-cyan-500/10 p-3.5 text-xs text-cyan-300">
                {message}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-5">
              {/* Email Input */}
              <div className="space-y-2">
                <label
                  htmlFor="email"
                  className="block text-xs font-medium uppercase tracking-wider text-zinc-300 font-mono"
                >
                  Email address
                </label>
                <input
                  id="email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@company.com"
                  className="w-full rounded-xl border border-zinc-800 bg-[#0b0d11] px-4 py-3 text-sm text-white placeholder:text-zinc-600 outline-none transition-all focus:border-cyan-500/60 focus:ring-1 focus:ring-cyan-500/30"
                />
              </div>

              {/* Password Input */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <label
                    htmlFor="password"
                    className="block text-xs font-medium uppercase tracking-wider text-zinc-300 font-mono"
                  >
                    Password
                  </label>
                  <Link
                    href="/forgot-password"
                    className="text-xs text-zinc-400 transition-colors hover:text-cyan-400"
                  >
                    Forgot password?
                  </Link>
                </div>

                <div className="relative">
                  <input
                    id="password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="current-password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    className="w-full rounded-xl border border-zinc-800 bg-[#0b0d11] px-4 py-3 pr-12 text-sm text-white placeholder:text-zinc-600 outline-none transition-all focus:border-cyan-500/60 focus:ring-1 focus:ring-cyan-500/30"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3.5 top-1/2 -translate-y-1/2 text-zinc-500 hover:text-zinc-300 transition-colors"
                    aria-label={showPassword ? "Hide password" : "Show password"}
                  >
                    {showPassword ? (
                      <EyeOff className="h-4 w-4" />
                    ) : (
                      <Eye className="h-4 w-4" />
                    )}
                  </button>
                </div>
              </div>

              {/* Submit CTA Button */}
              <button
                type="submit"
                disabled={loading}
                className="mt-2 w-full inline-flex items-center justify-center gap-2 rounded-xl bg-white px-5 py-3.5 text-sm font-semibold text-black transition-all hover:bg-zinc-200 active:scale-[0.99] disabled:opacity-70 shadow-sm"
              >
                <span>{loading ? "Authenticating..." : "Continue to workspace"}</span>
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>

            <div className="mt-8 text-center text-xs text-zinc-400">
              Don&apos;t have an account?{" "}
              <Link
                href="/signup"
                className="font-medium text-cyan-400 hover:text-cyan-300 transition-colors underline-offset-4 hover:underline"
              >
                Sign up
              </Link>
            </div>

            <div className="mt-6 text-center">
              <Link
                href="/"
                className="font-mono text-[11px] text-zinc-500 hover:text-zinc-400 transition-colors"
              >
                ← Back to home
              </Link>
            </div>
          </section>
        </div>
      </div>
    </main>
  );
}
