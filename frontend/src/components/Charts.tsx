"use client";

import React, { useState } from "react";
import { ChannelMetric, CohortRetention, FunnelStage, MetricSnapshot } from "@/lib/types";

export function RevenueTrajectoryChart({
  snapshots,
  targetMrr,
}: {
  snapshots: MetricSnapshot[];
  targetMrr: number;
}) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  if (!snapshots.length) {
    return (
      <div className="flex h-64 items-center justify-center text-sm text-slate-500">
        No revenue snapshots yet. Ingest metrics to visualize growth.
      </div>
    );
  }

  const width = 720;
  const height = 250;
  const padL = 56;
  const padR = 20;
  const padT = 20;
  const padB = 34;

  const maxVal = Math.max(...snapshots.map((s) => s.mrr), targetMrr, 1000) * 1.08;
  const minVal = Math.min(...snapshots.map((s) => s.mrr)) * 0.82;
  const span = Math.max(maxVal - minVal, 1);

  const xFor = (i: number) =>
    padL + (i / Math.max(snapshots.length - 1, 1)) * (width - padL - padR);
  const yFor = (val: number) =>
    height - padB - ((val - minVal) / span) * (height - padT - padB);

  const linePoints = snapshots.map((s, i) => `${xFor(i)},${yFor(s.mrr)}`).join(" ");
  const areaPath = `M ${xFor(0)},${height - padB} L ${snapshots
    .map((s, i) => `${xFor(i)},${yFor(s.mrr)}`)
    .join(" L ")} L ${xFor(snapshots.length - 1)},${height - padB} Z`;

  const targetY = yFor(targetMrr);
  const active = hoverIdx !== null ? snapshots[hoverIdx] : snapshots[snapshots.length - 1];

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="flex items-center gap-4">
          <span className="font-semibold text-white">
            {active.period_date}: <span className="text-emerald-400">${active.mrr.toLocaleString()}</span> MRR
          </span>
          <span className="text-slate-400">
            New: <span className="text-cyan-300">+${active.new_mrr.toLocaleString()}</span>
          </span>
          <span className="text-slate-400">
            Expansion: <span className="text-emerald-300">+${active.expansion_mrr.toLocaleString()}</span>
          </span>
          <span className="text-slate-400">
            Churn: <span className="text-rose-400">-${active.churned_mrr.toLocaleString()}</span>
          </span>
        </div>
        <span className="text-[11px] text-slate-500">
          Target MRR: ${targetMrr.toLocaleString()}
        </span>
      </div>

      <div className="w-full overflow-x-auto">
        <svg viewBox={`0 0 ${width} ${height}`} className="h-64 w-full min-w-[520px]">
          <defs>
            <linearGradient id="mrrGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#10b981" stopOpacity="0.35" />
              <stop offset="100%" stopColor="#10b981" stopOpacity="0.01" />
            </linearGradient>
          </defs>

          {[0, 0.25, 0.5, 0.75, 1].map((t) => {
            const val = minVal + span * t;
            const y = yFor(val);
            return (
              <g key={t}>
                <line x1={padL} x2={width - padR} y1={y} y2={y} stroke="#1e293b" strokeDasharray="3 3" />
                <text x={padL - 8} y={y + 4} textAnchor="end" className="fill-slate-500 text-[10px]">
                  ${Math.round(val / 1000)}k
                </text>
              </g>
            );
          })}

          {targetMrr <= maxVal && targetMrr >= minVal && (
            <g>
              <line
                x1={padL}
                x2={width - padR}
                y1={targetY}
                y2={targetY}
                stroke="#38bdf8"
                strokeWidth="1.2"
                strokeDasharray="6 4"
              />
              <text x={width - padR} y={targetY - 5} textAnchor="end" className="fill-sky-400 text-[10px]">
                Target
              </text>
            </g>
          )}

          <path d={areaPath} fill="url(#mrrGrad)" />
          <polyline
            fill="none"
            stroke="#10b981"
            strokeWidth="2.6"
            strokeLinecap="round"
            strokeLinejoin="round"
            points={linePoints}
          />

          {snapshots.map((s, i) => {
            const x = xFor(i);
            const y = yFor(s.mrr);
            const isHovered = hoverIdx === i;
            return (
              <g
                key={s.id}
                className="cursor-pointer"
                onMouseEnter={() => setHoverIdx(i)}
                onMouseLeave={() => setHoverIdx(null)}
              >
                <rect x={x - 16} y={padT} width={32} height={height - padT - padB} fill="transparent" />
                <circle
                  cx={x}
                  cy={y}
                  r={isHovered ? 5.5 : 3.5}
                  className={isHovered ? "fill-white stroke-emerald-400" : "fill-emerald-400 stroke-[#0B1120]"}
                  strokeWidth="2"
                />
                {(i % 2 === 0 || i === snapshots.length - 1) && (
                  <text x={x} y={height - 10} textAnchor="middle" className="fill-slate-500 text-[10px]">
                    {s.period_date.slice(2, 7)}
                  </text>
                )}
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}

export function ChannelRoiBars({ channels }: { channels: ChannelMetric[] }) {
  const maxRev = Math.max(...channels.map((c) => c.revenue), 1);
  return (
    <div className="space-y-3.5">
      {channels.map((ch) => {
        const pct = Math.max(8, Math.round((ch.revenue / maxRev) * 100));
        return (
          <div key={ch.id} className="space-y-1.5">
            <div className="flex items-center justify-between text-xs">
              <span className="font-medium text-slate-200">{ch.channel_name}</span>
              <div className="flex items-center gap-3">
                <span className="text-slate-400">${ch.revenue.toLocaleString()}</span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                    ch.roi_pct >= 500
                      ? "bg-emerald-500/15 text-emerald-300"
                      : ch.roi_pct >= 200
                      ? "bg-cyan-500/15 text-cyan-300"
                      : "bg-amber-500/15 text-amber-300"
                  }`}
                >
                  {ch.roi_pct.toFixed(0)}% ROI
                </span>
              </div>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-800/80">
              <div
                className="h-full rounded-full bg-gradient-to-r from-emerald-500 to-cyan-400 transition-all duration-500"
                style={{ width: `${pct}%` }}
              />
            </div>
            <div className="flex justify-between text-[11px] text-slate-500">
              <span>Spend: ${ch.spend.toLocaleString()}</span>
              <span>
                {ch.leads} leads → {ch.qualified_leads} SQL → {ch.conversions} closed
              </span>
            </div>
          </div>
        );
      })}
    </div>
  );
}

export function FunnelStagesView({ stages }: { stages: FunnelStage[] }) {
  const top = Math.max(stages[0]?.count || 1, 1);
  return (
    <div className="space-y-3">
      {stages.map((st) => {
        const widthPct = Math.max(12, Math.round((st.count / top) * 100));
        return (
          <div key={st.id} className="rounded-xl border border-slate-800/70 bg-slate-900/40 p-3">
            <div className="mb-1.5 flex items-center justify-between text-xs">
              <span className="font-medium text-slate-200">
                {st.stage_order}. {st.stage_name}
              </span>
              <div className="flex items-center gap-3">
                <span className="font-mono text-white">{st.count.toLocaleString()}</span>
                <span className="text-emerald-400">{st.conversion_rate.toFixed(1)}% conv</span>
                <span className="text-slate-500">{st.avg_days_in_stage.toFixed(1)}d avg</span>
              </div>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">
              <div
                className="h-full rounded-full bg-gradient-to-r from-cyan-500 to-violet-500"
                style={{ width: `${widthPct}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

export function CohortHeatmap({ cohorts }: { cohorts: CohortRetention[] }) {
  const cellClass = (val: number) => {
    if (val === 0) return "bg-slate-900/40 text-slate-600";
    if (val >= 95) return "bg-emerald-500/30 text-emerald-200";
    if (val >= 91) return "bg-emerald-500/20 text-emerald-300";
    return "bg-cyan-500/15 text-cyan-200";
  };

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-xs">
        <thead>
          <tr className="border-b border-slate-800 text-slate-400">
            <th className="py-2 pr-3 font-medium">Cohort</th>
            <th className="px-2 py-2 text-center font-medium">M0</th>
            <th className="px-2 py-2 text-center font-medium">M1</th>
            <th className="px-2 py-2 text-center font-medium">M2</th>
            <th className="px-2 py-2 text-center font-medium">M3</th>
            <th className="px-2 py-2 text-center font-medium">M4</th>
            <th className="px-2 py-2 text-center font-medium">M5</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800/60">
          {cohorts.map((c) => {
            const vals = [c.month_0, c.month_1, c.month_2, c.month_3, c.month_4, c.month_5];
            return (
              <tr key={c.id}>
                <td className="py-2 pr-3 font-mono text-slate-300">{c.cohort_month}</td>
                {vals.map((v, idx) => (
                  <td key={idx} className="p-1">
                    <div className={`rounded-md py-1.5 text-center font-mono text-[11px] ${cellClass(v)}`}>
                      {v > 0 ? `${v.toFixed(1)}%` : "—"}
                    </div>
                  </td>
                ))}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
