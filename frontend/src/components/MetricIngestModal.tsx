"use client";

import React, { useState } from "react";
import { Download, Upload, X } from "lucide-react";
import { api } from "@/lib/api";

interface MetricIngestModalProps {
  token: string;
  workspaceId: string;
  onClose: () => void;
  onSuccess: () => void;
}

export function MetricIngestModal({
  token,
  workspaceId,
  onClose,
  onSuccess,
}: MetricIngestModalProps) {
  const [tab, setTab] = useState<"manual" | "csv">("manual");
  const [periodDate, setPeriodDate] = useState("2027-01-01");
  const [mrr, setMrr] = useState("218500");
  const [newMrr, setNewMrr] = useState("21400");
  const [expansionMrr, setExpansionMrr] = useState("9200");
  const [churnedMrr, setChurnedMrr] = useState("2400");
  const [customers, setCustomers] = useState("258");
  const [cac, setCac] = useState("940");
  const [ltv, setLtv] = useState("8650");
  const [pipelineValue, setPipelineValue] = useState("740000");
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const downloadSampleCsv = () => {
    const content = [
      "period_date,mrr,new_mrr,expansion_mrr,churned_mrr,customers,cac,ltv,pipeline_value",
      "2027-01-01,218500,21400,9200,2400,258,940,8650,740000",
      "2027-02-01,234200,22800,10400,2100,274,915,8920,795000",
    ].join("\n");
    const blob = new Blob([content], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "growthgpt-sample-metrics.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      if (tab === "manual") {
        await api.ingestMetric(token, workspaceId, {
          period_date: periodDate,
          mrr: Number(mrr),
          new_mrr: Number(newMrr),
          expansion_mrr: Number(expansionMrr),
          churned_mrr: Number(churnedMrr),
          customers: Number(customers),
          cac: Number(cac),
          ltv: Number(ltv),
          pipeline_value: Number(pipelineValue),
        });
      } else {
        if (!csvFile) {
          setError("Please select a CSV file to upload.");
          setSubmitting(false);
          return;
        }
        await api.ingestCsv(token, workspaceId, csvFile);
      }
      onSuccess();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to ingest metrics");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div className="w-full max-w-lg rounded-3xl border border-slate-800 bg-[#0B1120] p-6 shadow-2xl">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h3 className="text-base font-semibold text-white">Ingest Revenue &amp; SaaS Telemetry</h3>
            <p className="text-xs text-slate-400">
              Updates KPIs, revenue trajectory charts, and AI Copilot context in real time.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mb-4 flex gap-2 rounded-xl border border-slate-800 bg-slate-900 p-1 text-xs">
          <button
            type="button"
            onClick={() => setTab("manual")}
            className={`flex-1 rounded-lg py-2 font-medium transition ${
              tab === "manual" ? "bg-slate-800 text-white" : "text-slate-400 hover:text-white"
            }`}
          >
            Manual Snapshot
          </button>
          <button
            type="button"
            onClick={() => setTab("csv")}
            className={`flex-1 rounded-lg py-2 font-medium transition ${
              tab === "csv" ? "bg-slate-800 text-white" : "text-slate-400 hover:text-white"
            }`}
          >
            Bulk CSV Upload
          </button>
        </div>

        {error && (
          <div className="mb-4 rounded-xl border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {tab === "manual" ? (
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <label className="mb-1 block text-slate-400">Period Date</label>
                <input
                  type="date"
                  value={periodDate}
                  onChange={(e) => setPeriodDate(e.target.value)}
                  className="w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="mb-1 block text-slate-400">MRR (USD)</label>
                <input
                  type="number"
                  value={mrr}
                  onChange={(e) => setMrr(e.target.value)}
                  className="w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="mb-1 block text-slate-400">New MRR</label>
                <input
                  type="number"
                  value={newMrr}
                  onChange={(e) => setNewMrr(e.target.value)}
                  className="w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="mb-1 block text-slate-400">Expansion MRR</label>
                <input
                  type="number"
                  value={expansionMrr}
                  onChange={(e) => setExpansionMrr(e.target.value)}
                  className="w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="mb-1 block text-slate-400">Churned MRR</label>
                <input
                  type="number"
                  value={churnedMrr}
                  onChange={(e) => setChurnedMrr(e.target.value)}
                  className="w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="mb-1 block text-slate-400">Active Customers</label>
                <input
                  type="number"
                  value={customers}
                  onChange={(e) => setCustomers(e.target.value)}
                  className="w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="mb-1 block text-slate-400">Blended CAC</label>
                <input
                  type="number"
                  value={cac}
                  onChange={(e) => setCac(e.target.value)}
                  className="w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="mb-1 block text-slate-400">Customer LTV</label>
                <input
                  type="number"
                  value={ltv}
                  onChange={(e) => setLtv(e.target.value)}
                  className="w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
              <div className="col-span-2">
                <label className="mb-1 block text-slate-400">Active Pipeline Value</label>
                <input
                  type="number"
                  value={pipelineValue}
                  onChange={(e) => setPipelineValue(e.target.value)}
                  className="w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-white"
                />
              </div>
            </div>
          ) : (
            <div className="space-y-3">
              <div className="rounded-2xl border border-dashed border-slate-700 bg-slate-900/50 p-5 text-center">
                <Upload className="mx-auto mb-2 h-6 w-6 text-emerald-400" />
                <p className="text-xs text-slate-300">
                  Upload a UTF-8 CSV with columns: <code className="text-emerald-300">period_date, mrr</code>
                </p>
                <input
                  type="file"
                  accept=".csv,text/csv"
                  onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
                  className="mt-3 block w-full text-xs text-slate-400 file:mr-3 file:rounded-lg file:border-0 file:bg-slate-800 file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-white hover:file:bg-slate-700"
                />
              </div>
              <button
                type="button"
                onClick={downloadSampleCsv}
                className="inline-flex items-center gap-1.5 text-xs text-cyan-400 hover:underline"
              >
                <Download className="h-3.5 w-3.5" />
                Download sample CSV template
              </button>
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-slate-800 px-4 py-2 text-xs font-medium text-slate-300 hover:bg-slate-900"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-xl bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-emerald-400 disabled:opacity-60"
            >
              {submitting ? "Ingesting..." : "Save & Recalculate"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
