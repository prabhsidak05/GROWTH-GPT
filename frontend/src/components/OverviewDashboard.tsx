"use client";

import React from "react";
import {
  AlertTriangle,
  ArrowUpRight,
  CheckCircle2,
  DollarSign,
  RefreshCw,
  Sparkles,
  Target,
  TrendingUp,
  UploadCloud,
  Users,
} from "lucide-react";
import { ChannelRoiBars, RevenueTrajectoryChart } from "./Charts";
import {
  AISummary,
  ChannelMetric,
  GrowthRecommendation,
  KPISummary,
  MetricSnapshot,
  RoleType,
} from "@/lib/types";

interface OverviewDashboardProps {
  kpis: KPISummary;
  snapshots: MetricSnapshot[];
  channels: ChannelMetric[];
  summary: AISummary | null;
  recommendations: GrowthRecommendation[];
  role: RoleType;
  refreshingAi: boolean;
  onRegenerateSummary: () => void;
  onOpenIngestModal: () => void;
  onGoToCopilot: () => void;
}

export function OverviewDashboard({
  kpis,
  snapshots,
  channels,
  summary,
  recommendations,
  role,
  refreshingAi,
  onRegenerateSummary,
  onOpenIngestModal,
  onGoToCopilot,
}: OverviewDashboardProps) {
  const canEdit = role !== "viewer";

  const cards = [
    {
      label: "Monthly Recurring Revenue",
      value: `$${kpis.mrr.toLocaleString()}`,
      sub: `${kpis.mrr_growth_pct >= 0 ? "+" : ""}${kpis.mrr_growth_pct}% MoM • $${(kpis.arr / 1000000).toFixed(2)}M ARR`,
      icon: DollarSign,
      accent: "text-emerald-400",
    },
    {
      label: "Net Revenue Retention",
      value: `${kpis.net_revenue_retention_pct.toFixed(1)}%`,
      sub: `Logo churn ${kpis.logo_churn_pct.toFixed(1)}% • NPS ${kpis.nps.toFixed(0)}`,
      icon: TrendingUp,
      accent: "text-cyan-400",
    },
    {
      label: "LTV : CAC Efficiency",
      value: `${kpis.ltv_cac_ratio.toFixed(1)}x`,
      sub: `CAC $${kpis.cac.toLocaleString()} • ${kpis.cac_payback_months.toFixed(1)}m payback`,
      icon: Target,
      accent: "text-violet-400",
    },
    {
      label: "Active Customers & Pipeline",
      value: `${kpis.customers.toLocaleString()}`,
      sub: `$${Math.round(kpis.pipeline_value / 1000).toLocaleString()}k pipeline (${kpis.win_rate.toFixed(1)}% win)`,
      icon: Users,
      accent: "text-amber-400",
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            {kpis.workspace_name} — Executive Pulse
          </h1>
          <p className="text-xs text-slate-400">
            Target MRR Attainment:{" "}
            <span className="font-semibold text-emerald-400">{kpis.target_attainment_pct}%</span>{" "}
            (${kpis.mrr.toLocaleString()} / ${kpis.target_mrr.toLocaleString()})
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          {canEdit && (
            <button
              type="button"
              onClick={onOpenIngestModal}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-medium text-slate-200 transition hover:bg-slate-800"
            >
              <UploadCloud className="h-3.5 w-3.5 text-cyan-400" />
              Ingest CSV / Metrics
            </button>
          )}
          <button
            type="button"
            onClick={onGoToCopilot}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-emerald-500 to-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 shadow-lg shadow-emerald-500/20 transition hover:brightness-110"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Ask GrowthGPT Analyst
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map((c) => (
          <div
            key={c.label}
            className="rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5 shadow-lg shadow-black/20"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-400">{c.label}</span>
              <c.icon className={`h-4 w-4 ${c.accent}`} />
            </div>
            <div className="mt-2.5 text-2xl font-bold tracking-tight text-white">{c.value}</div>
            <div className="mt-1.5 text-[11px] text-slate-400">{c.sub}</div>
          </div>
        ))}
      </div>

      {/* Main Chart + AI Executive Brief */}
      <div className="grid gap-6 xl:grid-cols-12">
        <div className="rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5 xl:col-span-7">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-white">MRR Growth Trajectory</h2>
              <p className="text-xs text-slate-400">12-month recurring revenue vs. workspace target</p>
            </div>
            <span className="rounded-full bg-emerald-500/10 px-2.5 py-1 text-[11px] font-medium text-emerald-300">
              {snapshots.length} periods
            </span>
          </div>
          <RevenueTrajectoryChart snapshots={snapshots} targetMrr={kpis.target_mrr} />
        </div>

        <div className="flex flex-col justify-between rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5 xl:col-span-5">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-emerald-400" />
                <h2 className="text-sm font-semibold text-white">AI Executive Brief</h2>
              </div>
              {canEdit && (
                <button
                  type="button"
                  onClick={onRegenerateSummary}
                  disabled={refreshingAi}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1 text-[11px] text-slate-300 hover:bg-slate-800 disabled:opacity-50"
                >
                  <RefreshCw className={`h-3 w-3 ${refreshingAi ? "animate-spin" : ""}`} />
                  Refresh
                </button>
              )}
            </div>

            {summary ? (
              <div className="space-y-3">
                <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-3">
                  <div className="text-xs font-semibold text-emerald-300">{summary.headline}</div>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-300">
                    {summary.executive_summary}
                  </p>
                </div>

                <div className="space-y-1.5">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    Key Wins
                  </div>
                  {summary.key_wins.slice(0, 2).map((w, i) => (
                    <div key={i} className="flex items-start gap-2 text-xs text-slate-300">
                      <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
                      <span>{w}</span>
                    </div>
                  ))}
                </div>

                <div className="space-y-1.5">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    Risk Alerts
                  </div>
                  {summary.risk_alerts.slice(0, 2).map((r, i) => (
                    <div key={i} className="flex items-start gap-2 text-xs text-amber-200/90">
                      <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-400" />
                      <span>{r}</span>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="text-xs text-slate-500">Generating executive brief...</div>
            )}
          </div>

          {summary && (
            <div className="mt-4 flex items-center justify-between border-t border-slate-800/80 pt-3 text-[11px] text-slate-500">
              <span>Model: {summary.model_used}</span>
              <button
                type="button"
                onClick={onGoToCopilot}
                className="inline-flex items-center gap-1 text-cyan-400 hover:underline"
              >
                View playbooks <ArrowUpRight className="h-3 w-3" />
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Bottom Row: Top Recommendations + Channel Attribution */}
      <div className="grid gap-6 xl:grid-cols-12">
        <div className="rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5 xl:col-span-6">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-white">Top Scored Growth Recommendations</h2>
              <p className="text-xs text-slate-400">Ranked by composite Impact × Confidence / Effort</p>
            </div>
            <button
              type="button"
              onClick={onGoToCopilot}
              className="text-xs font-medium text-emerald-400 hover:underline"
            >
              Manage all
            </button>
          </div>
          <div className="space-y-3">
            {recommendations.slice(0, 3).map((rec) => (
              <div
                key={rec.id}
                className="rounded-xl border border-slate-800/80 bg-slate-900/40 p-3.5"
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="rounded-md bg-cyan-500/15 px-2 py-0.5 text-[10px] font-semibold uppercase text-cyan-300">
                        {rec.category}
                      </span>
                      <span className="text-[11px] font-semibold text-emerald-400">
                        +${rec.expected_arr_lift.toLocaleString()} ARR lift
                      </span>
                    </div>
                    <h3 className="mt-1.5 text-xs font-semibold text-white">{rec.title}</h3>
                  </div>
                  <div className="shrink-0 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-1 text-center">
                    <div className="text-[10px] text-emerald-300">Score</div>
                    <div className="font-mono text-xs font-bold text-white">{rec.priority_score}</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5 xl:col-span-6">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-white">Channel Attribution &amp; ROI</h2>
              <p className="text-xs text-slate-400">
                Blended ROI: <span className="text-emerald-400">{kpis.blended_channel_roi_pct}%</span>
              </p>
            </div>
          </div>
          <ChannelRoiBars channels={channels} />
        </div>
      </div>
    </div>
  );
}
