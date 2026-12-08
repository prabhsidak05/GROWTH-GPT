"use client";

import React, { useState } from "react";
import {
  ArrowRight,
  BarChart3,
  Database,
  Layers,
  Lock,
  Sparkles,
  Zap,
} from "lucide-react";
import { api } from "@/lib/api";
import { TokenPair } from "@/lib/types";

interface AuthScreenProps {
  onAuthenticated: (pair: TokenPair) => void;
}

export function AuthScreen({ onAuthenticated }: AuthScreenProps) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("alex@growthgpt.io");
  const [password, setPassword] = useState("GrowthGPT2026!");
  const [fullName, setFullName] = useState("");
  const [workspaceName, setWorkspaceName] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const pair =
        mode === "login"
          ? await api.login(email, password)
          : await api.register({ email, full_name: fullName, password, workspace_name: workspaceName || undefined });
      onAuthenticated(pair);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  };

  const handleDemoLogin = async () => {
    setLoading(true);
    setError(null);
    try {
      const pair = await api.demoLogin();
      onAuthenticated(pair);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Demo login failed");
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleOAuth = async () => {
    setLoading(true);
    setError(null);
    try {
      const urlData = await api.googleOAuthUrl();
      if (urlData.mode === "live") {
        window.location.href = urlData.authorization_url;
        return;
      }
      const pair = await api.googleOAuthCallback({
        code: "sandbox_google_grant",
        state: urlData.state,
        email: "alex@growthgpt.io",
        full_name: "Alex Rivera",
      });
      onAuthenticated(pair);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Google OAuth failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#060913] px-6 py-10">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top_left,_rgba(16,185,129,0.14),_transparent_45%),radial-gradient(ellipse_at_bottom_right,_rgba(56,189,248,0.12),_transparent_45%)]" />

      <div className="relative mx-auto grid max-w-6xl items-center gap-12 lg:grid-cols-12 lg:py-8">
        <div className="space-y-8 lg:col-span-7">
          <div className="inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-1.5 text-xs font-medium text-emerald-300">
            <Sparkles className="h-3.5 w-3.5" />
            Multi-Tenant AI Revenue &amp; Growth Command Center
          </div>

          <div className="space-y-4">
            <h1 className="text-4xl font-bold tracking-tight text-white sm:text-5xl">
              Turn SaaS Telemetry into{" "}
              <span className="bg-gradient-to-r from-emerald-400 via-cyan-300 to-sky-400 bg-clip-text text-transparent">
                Compounding ARR
              </span>
            </h1>
            <p className="max-w-xl text-base leading-relaxed text-slate-400">
              GrowthGPT unifies CRM pipeline data, unit economics, and OpenAI-powered strategic
              intelligence inside a workspace-scoped, RBAC-governed platform built for founders and
              revenue teams.
            </p>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            {[
              {
                icon: Layers,
                title: "Multi-Tenant RBAC",
                desc: "Workspace-scoped teams with Owner, Admin, Analyst, and Viewer roles + JWT & Google OAuth.",
              },
              {
                icon: Database,
                title: "DB-Agnostic Repository",
                desc: "SQLAlchemy 2.0 layer supporting PostgreSQL, MySQL, and Supabase interchangeably.",
              },
              {
                icon: BarChart3,
                title: "35 REST Endpoints",
                desc: "Live KPIs, revenue waterfalls, cohort heatmaps, CSV ingestion, and Salesforce/HubSpot OAuth.",
              },
              {
                icon: Zap,
                title: "OpenAI Growth Copilot",
                desc: "Executive AI briefs, ICE-scored recommendation engine, and grounded analyst chat.",
              },
            ].map((item) => (
              <div
                key={item.title}
                className="rounded-2xl border border-slate-800/80 bg-slate-900/50 p-4 backdrop-blur"
              >
                <item.icon className="mb-2.5 h-5 w-5 text-emerald-400" />
                <h3 className="text-sm font-semibold text-white">{item.title}</h3>
                <p className="mt-1 text-xs leading-relaxed text-slate-400">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-5">
          <div className="rounded-3xl border border-slate-800 bg-[#0B1120]/95 p-7 shadow-2xl shadow-black/50 backdrop-blur">
            <div className="mb-6 flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-400 to-cyan-500 text-slate-950 font-bold">
                  G
                </div>
                <div>
                  <div className="text-sm font-bold text-white">GrowthGPT</div>
                  <div className="text-[11px] text-slate-400">Workspace Access</div>
                </div>
              </div>
              <div className="flex rounded-lg border border-slate-800 bg-slate-900 p-0.5 text-xs">
                <button
                  type="button"
                  onClick={() => setMode("login")}
                  className={`rounded-md px-3 py-1 font-medium transition ${
                    mode === "login" ? "bg-slate-800 text-white" : "text-slate-400 hover:text-white"
                  }`}
                >
                  Sign In
                </button>
                <button
                  type="button"
                  onClick={() => setMode("register")}
                  className={`rounded-md px-3 py-1 font-medium transition ${
                    mode === "register" ? "bg-slate-800 text-white" : "text-slate-400 hover:text-white"
                  }`}
                >
                  Register
                </button>
              </div>
            </div>

            <button
              type="button"
              onClick={handleDemoLogin}
              disabled={loading}
              className="mb-5 flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-emerald-500 to-cyan-500 px-4 py-3 text-sm font-semibold text-slate-950 shadow-lg shadow-emerald-500/20 transition hover:brightness-110 disabled:opacity-60"
            >
              <Sparkles className="h-4 w-4" />
              One-Click Demo Workspace (Acme Cloud AI)
              <ArrowRight className="h-4 w-4" />
            </button>

            <div className="relative mb-5 flex items-center justify-center">
              <div className="h-px w-full bg-slate-800" />
              <span className="bg-[#0B1120] px-3 text-[11px] uppercase tracking-wider text-slate-500">
                or authenticate
              </span>
              <div className="h-px w-full bg-slate-800" />
            </div>

            {error && (
              <div className="mb-4 rounded-xl border border-rose-500/40 bg-rose-500/10 px-3.5 py-2.5 text-xs text-rose-300">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-3.5">
              {mode === "register" && (
                <>
                  <div>
                    <label className="mb-1 block text-xs font-medium text-slate-300">Full Name</label>
                    <input
                      type="text"
                      required
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="Elena Vance"
                      className="w-full rounded-xl border border-slate-800 bg-slate-900/90 px-3.5 py-2.5 text-sm text-white outline-none transition focus:border-emerald-500"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium text-slate-300">
                      Workspace Name
                    </label>
                    <input
                      type="text"
                      value={workspaceName}
                      onChange={(e) => setWorkspaceName(e.target.value)}
                      placeholder="Nebula Cloud AI"
                      className="w-full rounded-xl border border-slate-800 bg-slate-900/90 px-3.5 py-2.5 text-sm text-white outline-none transition focus:border-emerald-500"
                    />
                  </div>
                </>
              )}

              <div>
                <label className="mb-1 block text-xs font-medium text-slate-300">Work Email</label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-xl border border-slate-800 bg-slate-900/90 px-3.5 py-2.5 text-sm text-white outline-none transition focus:border-emerald-500"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-medium text-slate-300">Password</label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-xl border border-slate-800 bg-slate-900/90 px-3.5 py-2.5 text-sm text-white outline-none transition focus:border-emerald-500"
                />
              </div>

              <button
                type="submit"
                disabled={loading}
                className="flex w-full items-center justify-center gap-2 rounded-xl border border-slate-700 bg-slate-800 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-slate-700 disabled:opacity-60"
              >
                <Lock className="h-3.5 w-3.5 text-slate-400" />
                {mode === "login" ? "Sign In with JWT" : "Create Workspace & Account"}
              </button>
            </form>

            <button
              type="button"
              onClick={handleGoogleOAuth}
              disabled={loading}
              className="mt-3 flex w-full items-center justify-center gap-2 rounded-xl border border-slate-800 bg-slate-900/70 px-4 py-2.5 text-xs font-medium text-slate-200 transition hover:border-slate-700 hover:bg-slate-900"
            >
              <span className="inline-flex h-4 w-4 items-center justify-center rounded-full bg-white text-[10px] font-bold text-slate-900">
                G
              </span>
              Continue with Google OAuth 2.0
            </button>

            <p className="mt-4 text-center text-[11px] text-slate-500">
              Demo credentials: <span className="font-mono text-slate-400">alex@growthgpt.io</span> /{" "}
              <span className="font-mono text-slate-400">GrowthGPT2026!</span> (Owner) or{" "}
              <span className="font-mono text-slate-400">jordan@growthgpt.io</span> (Viewer RBAC)
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
