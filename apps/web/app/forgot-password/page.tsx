"use client";

import Link from "next/link";
import { useState } from "react";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [submitted, setSubmitted] = useState(false);

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitted(true);
  }

  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[#090a0d] px-5 py-12 text-white">
      <div className="pointer-events-none absolute left-1/2 top-0 h-[400px] w-[600px] -translate-x-1/2 rounded-full bg-indigo-500/[0.07] blur-[100px]" />

      <div className="relative z-10 w-full max-w-md rounded-3xl border border-white/10 bg-[#101116]/80 p-7 shadow-2xl sm:p-10 lg:p-12">
        <Link href="/" className="mb-12 flex items-center gap-3">
          <span className="flex h-12 w-12 items-center justify-center rounded-2xl border border-indigo-300/20 bg-indigo-300/10 text-xl text-indigo-200">
            ◈
          </span>

          <span className="text-xl font-semibold">
            Agent<span className="text-indigo-300">Cloud</span>
          </span>
        </Link>

        {!submitted ? (
          <>
            <p className="font-mono text-xs uppercase tracking-[0.18em] text-indigo-300">
              Account recovery
            </p>

            <h1 className="mt-4 text-3xl font-semibold tracking-tight">
              Forgot password?
            </h1>

            <p className="mt-3 text-sm leading-7 text-gray-400">
              No worries. Enter the email address associated with your account
              and we'll help you get back in.
            </p>

            <form onSubmit={handleSubmit} className="mt-8 space-y-5">
              <div>
                <label
                  htmlFor="email"
                  className="mb-2 block text-sm text-gray-300"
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
                  className="w-full rounded-xl border border-white/10 bg-black/20 px-4 py-3.5 text-sm outline-none transition placeholder:text-gray-600 focus:border-indigo-300/60 focus:ring-2 focus:ring-indigo-300/10"
                />
              </div>

              <button
                type="submit"
                className="flex w-full items-center justify-center gap-3 rounded-xl bg-white px-5 py-3.5 text-sm font-semibold text-black transition hover:bg-gray-200"
              >
                Reset password <span>→</span>
              </button>
            </form>
          </>
        ) : (
          <div>
            <div className="mb-6 flex h-14 w-14 items-center justify-center rounded-2xl border border-indigo-300/20 bg-indigo-300/10 text-2xl text-indigo-200">
              ✓
            </div>

            <p className="font-mono text-xs uppercase tracking-[0.18em] text-indigo-300">
              Request received
            </p>

            <h1 className="mt-4 text-3xl font-semibold tracking-tight">
              Check your email
            </h1>

            <p className="mt-4 text-sm leading-7 text-gray-400">
              If an account exists for{" "}
              <span className="break-all text-white">{email}</span>, you'll
              receive instructions to reset your password.
            </p>

            <button
              onClick={() => setSubmitted(false)}
              className="mt-7 text-sm text-indigo-300 transition hover:text-indigo-200"
            >
              Try another email
            </button>
          </div>
        )}

        <div className="my-8 h-px bg-white/10" />

        <Link
          href="/login"
          className="flex items-center justify-center gap-2 text-sm text-gray-400 transition hover:text-white"
        >
          <span>←</span> Back to login
        </Link>
      </div>
    </main>
  );
}