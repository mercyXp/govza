"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ArrowLeft, Lock, PhoneCall } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { apiFetch } from "@/lib/api";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Password is required"),
});

type LoginValues = z.infer<typeof loginSchema>;

export default function AdminLoginPage() {
  const router = useRouter();
  const { login } = useAuth();
  const [serverError, setServerError] = useState<string | null>(null);
  const [resetMode, setResetMode] = useState(false);
  const [resetEmail, setResetEmail] = useState("");
  const [resetMessage, setResetMessage] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
  });

  async function onSubmit(values: LoginValues) {
    setServerError(null);
    try {
      await login(values.email, values.password);
      router.push("/admin");
    } catch (err) {
      setServerError(err instanceof Error ? err.message : "Authentication failed");
    }
  }

  async function handleResetRequest(e: React.FormEvent) {
    e.preventDefault();
    setResetMessage(null);
    try {
      const res = await apiFetch<{ message: string; dev_reset_token?: string }>(
        "/api/v1/auth/password-reset-request",
        { method: "POST", body: JSON.stringify({ email: resetEmail }) }
      );
      setResetMessage(
        res.dev_reset_token
          ? `${res.message} Dev reset token: ${res.dev_reset_token}`
          : res.message
      );
    } catch (err) {
      setResetMessage(err instanceof Error ? err.message : "Reset failed");
    }
  }

  return (
    <div className="flex min-h-screen flex-col justify-center bg-navy-950 px-4 py-12 sm:px-6 lg:px-8">
      <div className="mx-auto w-full max-w-md">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-sm text-slate-400 hover:text-white"
        >
          <ArrowLeft className="h-4 w-4" /> Back to GovZa website
        </Link>

        <div className="mt-6 rounded-2xl border border-slate-800 bg-white p-8 shadow-2xl">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-navy-950 text-emerald-400">
              <PhoneCall className="h-5 w-5" />
            </span>
            <div>
              <h1 className="text-xl font-bold text-slate-900">GovZa Admin Console</h1>
              <p className="text-xs text-slate-500">Authenticated staff &amp; operations portal</p>
            </div>
          </div>

          {!resetMode ? (
            <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4">
              {serverError && (
                <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">
                  {serverError}
                </div>
              )}

              <div>
                <label className="block text-sm font-medium text-slate-700" htmlFor="email">
                  Email address
                </label>
                <input
                  id="email"
                  type="email"
                  autoComplete="email"
                  {...register("email")}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-emerald-500 focus:outline-none"
                  placeholder="admin@govza.example"
                />
                {errors.email && (
                  <p className="mt-1 text-xs text-rose-600">{errors.email.message}</p>
                )}
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700" htmlFor="password">
                  Password
                </label>
                <input
                  id="password"
                  type="password"
                  autoComplete="current-password"
                  {...register("password")}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-emerald-500 focus:outline-none"
                />
                {errors.password && (
                  <p className="mt-1 text-xs text-rose-600">{errors.password.message}</p>
                )}
              </div>

              <button
                type="submit"
                disabled={isSubmitting}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-navy-950 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-navy-800 disabled:opacity-60"
              >
                <Lock className="h-4 w-4 text-emerald-400" />
                {isSubmitting ? "Signing in..." : "Sign in"}
              </button>

              <button
                type="button"
                onClick={() => setResetMode(true)}
                className="w-full text-center text-xs font-medium text-slate-500 hover:text-slate-800"
              >
                Forgot password or need recovery?
              </button>
            </form>
          ) : (
            <form onSubmit={handleResetRequest} className="mt-6 space-y-4">
              <p className="text-sm text-slate-600">
                Enter your administrator email to initiate a password reset, or use{" "}
                <code className="rounded bg-slate-100 px-1 py-0.5 text-xs">
                  python manage.py reset-admin-password
                </code>{" "}
                on the server.
              </p>
              {resetMessage && (
                <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-800">
                  {resetMessage}
                </div>
              )}
              <input
                type="email"
                required
                value={resetEmail}
                onChange={(e) => setResetEmail(e.target.value)}
                placeholder="admin@govza.example"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
              />
              <div className="flex gap-2">
                <button
                  type="submit"
                  className="flex-1 rounded-xl bg-emerald-600 px-4 py-2 text-sm font-semibold text-white"
                >
                  Request Reset
                </button>
                <button
                  type="button"
                  onClick={() => setResetMode(false)}
                  className="rounded-xl border border-slate-300 px-4 py-2 text-sm text-slate-700"
                >
                  Back
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
