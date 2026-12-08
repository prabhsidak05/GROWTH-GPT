"use client";

import React from "react";
import { UploadCloud } from "lucide-react";
import {
  ChannelRoiBars,
  CohortHeatmap,
  FunnelStagesView,
  RevenueTrajectoryChart,
} from "./Charts";
import {
  ChannelMetric,
  CohortRetention,
  FunnelStage,
  KPISummary,
  MetricSnapshot,
  RoleType,
} from "@/lib/types";

interface AnalyticsViewProps {
  kpis: KPISummary;
  snapshots: MetricSnapshot[];
  channels: ChannelMetric[];
  funnel: FunnelStage[];
  cohorts: CohortRetention[];
  role: RoleType;
  onOpenIngestModal: () => void;
}

export function AnalyticsView({
  kpis,
  snapshots,
  channels,
  funnel,
  cohorts,
  role,
  onOpenIngestModal,
}: AnalyticsViewProps) {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Revenue, Funnels &amp; Cohort Retention</h1>
          <p className="text-xs text-slate-400">
            Deep-dive attribution across acquisition channels, sales pipeline velocity, and monthly cohorts.
          </p>
        </div>
        {role !== "viewer" && (
          <button
            type="button"
            onClick={onOpenIngestModal}
            className="inline-flex items-center gap-2 rounded-xl bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-emerald-400"
          >
            <UploadCloud className="h-3.5 w-3.5" />
            Ingest Snapshot / CSV
          </button>
        )}
      </div>

      <div className="rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5">
        <h2 className="mb-3 text-sm font-semibold text-white">12-Month Recurring Revenue Waterfall</h2>
        <RevenueTrajectoryChart snapshots={snapshots} targetMrr={kpis.target_mrr} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5">
          <h2 className="mb-1 text-sm font-semibold text-white">Lifecycle Conversion Funnel</h2>
          <p className="mb-4 text-xs text-slate-400">
            Stage-by-stage volume, step conversion, and average deal dwell time
          </p>
          <FunnelStagesView stages={funnel} />
        </div>

        <div className="rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5">
          <h2 className="mb-1 text-sm font-semibold text-white">Acquisition Channel Performance</h2>
          <p className="mb-4 text-xs text-slate-400">
            Attributed closed-won revenue vs. spend across marketing &amp; outbound channels
          </p>
          <ChannelRoiBars channels={channels} />
        </div>
      </div>

      <div className="rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5">
        <h2 className="mb-1 text-sm font-semibold text-white">Logo Retention Cohort Matrix</h2>
        <p className="mb-4 text-xs text-slate-400">
          Percentage of accounts retained across Months 0–5 by signup cohort
        </p>
        <CohortHeatmap cohorts={cohorts} />
      </div>
    </div>
  );
}
