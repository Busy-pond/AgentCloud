"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { authApi } from "@/lib/api/authApi";
import { ArrowRight, Loader2, AlertCircle, Terminal } from "lucide-react";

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
        name
          .trim()
          .toLowerCase()
          .replace(/[^a-z0-9_]/g, "_")
          .slice(0, 30) || email.split("@")[0];

      await authApi.register({
        email,
        username: username.length >= 3 ? username : `${username}123`,
        password,
      });

      setMessage("Account created. Entering workspace...");
      setTimeout(() => {
        router.push("/projects");
      }, 400);
    } catch (err: unknown) {
      const errMsg =
        err instanceof Error ? err.message : "Account registration failed.";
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
    <main className="flex min-h-screen flex-col items-center justify-center bg-[#09090b] px-4 py-12 text-zinc-100">
      <div className="w-full max-w-md">
        <div className="mb-6 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2 text-zinc-100">
            <span className="flex h-6 w-6 items-center justify-center rounded border border-zinc-700 bg-zinc-900 font-mono text-[11px] font-semibold">
              AC
            </span>
            <span className="text-sm font-semibold tracking-tight">
              AgentCloud
            </span>
          </Link>
          <span className="font-mono text-[11px] text-zinc-500">
            Developer Onboarding
          </span>
        </div>

        <div className="rounded-lg border border-zinc-800 bg-[#121215] p-6 shadow-2xl">
          <h1 className="text-lg font-semibold text-zinc-100">
            Create your workspace account
          </h1>
          <p className="mt-1 text-xs text-zinc-400">
            Connect repositories, run sandboxed builds, and automate fixes.
          </p>

          <form onSubmit={handleSubmit} className="mt-5 space-y-3.5">
            {error && (
              <div className="flex items-start gap-2 rounded-md border border-red-500/30 bg-red-950/20 p-3 text-xs text-red-300">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-400" />
                <div className="space-y-1">
                  <p>{error}</p>
                  <button
                    type="button"
                    onClick={handleGuestAccess}
                    className="font-semibold text-zinc-100 underline underline-offset-2"
                  >
                    Continue in Demo / Operator Mode →
                  </button>
                </div>
              </div>
            )}

            {message && (
              <p className="rounded-md border border-emerald-500/30 bg-emerald-950/20 p-3 text-xs text-emerald-300">
                {message}
              </p>
            )}

            <div>
              <label
                htmlFor="name"
                className="mb-1 block text-xs font-medium text-zinc-300"
              >
                Username / Full Name
              </label>
              <input
                id="name"
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="alex_dev"
                className="h-9 w-full rounded-md border border-zinc-800 bg-[#09090b] px-3 text-xs text-zinc-100 placeholder-zinc-600 focus:border-zinc-600 focus:outline-none"
              />
            </div>

            <div>
              <label
                htmlFor="email"
                className="mb-1 block text-xs font-medium text-zinc-300"
              >
                Work Email
              </label>
              <input
                id="email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="developer@example.com"
                className="h-9 w-full rounded-md border border-zinc-800 bg-[#09090b] px-3 text-xs text-zinc-100 placeholder-zinc-600 focus:border-zinc-600 focus:outline-none"
              />
            </div>

            <div>
              <label
                htmlFor="password"
                className="mb-1 block text-xs font-medium text-zinc-300"
              >
                Password
              </label>
              <div className="relative">
                <input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Min. 6 characters"
                  className="h-9 w-full rounded-md border border-zinc-800 bg-[#09090b] px-3 pr-16 text-xs text-zinc-100 placeholder-zinc-600 focus:border-zinc-600 focus:outline-none"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 font-mono text-[11px] text-zinc-400 hover:text-zinc-200"
                >
                  {showPassword ? "Hide" : "Show"}
                </button>
              </div>
            </div>

            <div>
              <label
                htmlFor="confirmPassword"
                className="mb-1 block text-xs font-medium text-zinc-300"
              >
                Confirm Password
              </label>
              <input
                id="confirmPassword"
                type={showPassword ? "text" : "password"}
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Repeat password"
                className="h-9 w-full rounded-md border border-zinc-800 bg-[#09090b] px-3 text-xs text-zinc-100 placeholder-zinc-600 focus:border-zinc-600 focus:outline-none"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="flex h-9 w-full items-center justify-center gap-1.5 rounded-md bg-zinc-100 px-4 text-xs font-semibold text-zinc-950 transition-colors hover:bg-white disabled:opacity-50"
            >
              {loading ? (
                <>
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  <span>Creating account...</span>
                </>
              ) : (
                <>
                  <span>Create Account</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </>
              )}
            </button>

            <button
              type="button"
              onClick={handleGuestAccess}
              className="flex h-9 w-full items-center justify-center gap-1.5 rounded-md border border-zinc-800 bg-zinc-900 px-4 text-xs font-medium text-zinc-300 transition-colors hover:border-zinc-700 hover:text-white"
            >
              <Terminal className="h-3.5 w-3.5 text-zinc-400" />
              <span>Instant Operator Access (Demo Session)</span>
            </button>
          </form>

          <div className="mt-5 flex items-center justify-between border-t border-zinc-800 pt-4 text-xs text-zinc-400">
            <span>Already have an account?</span>
            <Link
              href="/login"
              className="font-semibold text-zinc-200 hover:underline"
            >
              Sign in →
            </Link>
          </div>
        </div>
      </div>
    </main>
  );
}
