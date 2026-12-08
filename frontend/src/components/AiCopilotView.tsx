"use client";

import React, { useState } from "react";
import {
  Bot,
  CheckCircle2,
  MessageSquare,
  Plus,
  RefreshCw,
  Send,
  Sparkles,
} from "lucide-react";
import { api } from "@/lib/api";
import {
  AISummary,
  ChatSession,
  GrowthRecommendation,
  RoleType,
} from "@/lib/types";

interface AiCopilotViewProps {
  token: string;
  workspaceId: string;
  role: RoleType;
  summary: AISummary | null;
  recommendations: GrowthRecommendation[];
  sessions: ChatSession[];
  activeSession: ChatSession | null;
  onSummaryUpdated: (s: AISummary) => void;
  onRecommendationsUpdated: (recs: GrowthRecommendation[]) => void;
  onSelectSession: (sessionId: string) => void;
  onNewChatSession: () => void;
  onChatSent: (sessionId: string) => Promise<void>;
}

const QUICK_PROMPTS = [
  "Analyze our channel ROI and where to reallocate budget",
  "Where is our pipeline conversion bottleneck?",
  "Evaluate our NRR, churn, and cohort retention health",
  "What is the fastest path to hit our target MRR?",
];

export function AiCopilotView({
  token,
  workspaceId,
  role,
  summary,
  recommendations,
  sessions,
  activeSession,
  onSummaryUpdated,
  onRecommendationsUpdated,
  onSelectSession,
  onNewChatSession,
  onChatSent,
}: AiCopilotViewProps) {
  const [focusArea, setFocusArea] = useState("overall");
  const [generatingSummary, setGeneratingSummary] = useState(false);
  const [generatingRecs, setGeneratingRecs] = useState(false);
  const [chatInput, setChatInput] = useState("");
  const [sendingChat, setSendingChat] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canAct = role !== "viewer";

  const handleGenerateSummary = async () => {
    setGeneratingSummary(true);
    setError(null);
    try {
      const s = await api.generateAISummary(token, workspaceId, focusArea);
      onSummaryUpdated(s);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate summary");
    } finally {
      setGeneratingSummary(false);
    }
  };

  const handleGenerateRecs = async () => {
    setGeneratingRecs(true);
    setError(null);
    try {
      await api.generateRecommendations(token, workspaceId);
      const all = await api.listRecommendations(token, workspaceId);
      onRecommendationsUpdated(all);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate recommendations");
    } finally {
      setGeneratingRecs(false);
    }
  };

  const handleStatusChange = async (
    recId: string,
    status: GrowthRecommendation["status"]
  ) => {
    try {
      const updated = await api.updateRecommendationStatus(token, workspaceId, recId, status);
      onRecommendationsUpdated(
        recommendations.map((r) => (r.id === recId ? updated : r))
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Status update failed");
    }
  };

  const handleSendChat = async (text?: string) => {
    const prompt = (text ?? chatInput).trim();
    if (!prompt) return;
    setSendingChat(true);
    setError(null);
    if (!text) setChatInput("");
    try {
      const res = await api.sendChatMessage(
        token,
        workspaceId,
        prompt,
        activeSession?.id
      );
      await onChatSent(res.session_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Chat failed");
    } finally {
      setSendingChat(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">AI Growth Copilot &amp; Strategy Engine</h1>
          <p className="text-xs text-slate-400">
            OpenAI-powered executive briefs, ICE-scored growth playbooks, and conversational analyst grounded in live KPIs.
          </p>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-300">
          {error}
        </div>
      )}

      {/* Executive AI Brief */}
      <div className="rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-emerald-400" />
            <h2 className="text-sm font-semibold text-white">Executive AI Summary</h2>
          </div>
          {canAct && (
            <div className="flex items-center gap-2">
              <select
                value={focusArea}
                onChange={(e) => setFocusArea(e.target.value)}
                className="rounded-xl border border-slate-800 bg-slate-900 px-3 py-1.5 text-xs text-slate-200"
              >
                <option value="overall">Overall Growth</option>
                <option value="revenue">Revenue &amp; ARR</option>
                <option value="retention">Retention &amp; NRR</option>
                <option value="acquisition">Acquisition &amp; CAC</option>
              </select>
              <button
                type="button"
                onClick={handleGenerateSummary}
                disabled={generatingSummary}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-500 px-3.5 py-1.5 text-xs font-semibold text-slate-950 hover:bg-emerald-400 disabled:opacity-60"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${generatingSummary ? "animate-spin" : ""}`} />
                Generate Brief
              </button>
            </div>
          )}
        </div>

        {summary && (
          <div className="grid gap-4 lg:grid-cols-12">
            <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-4 lg:col-span-6">
              <div className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
                Focus: {summary.focus_area}
              </div>
              <h3 className="mt-1 text-base font-bold text-white">{summary.headline}</h3>
              <p className="mt-2 text-xs leading-relaxed text-slate-300">
                {summary.executive_summary}
              </p>
              <div className="mt-3 text-[11px] text-slate-500">Engine: {summary.model_used}</div>
            </div>
            <div className="space-y-2 rounded-xl border border-slate-800 bg-slate-900/40 p-4 lg:col-span-3">
              <div className="text-xs font-semibold text-emerald-300">Key Wins</div>
              {summary.key_wins.map((w, i) => (
                <div key={i} className="flex items-start gap-2 text-xs text-slate-300">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
                  <span>{w}</span>
                </div>
              ))}
            </div>
            <div className="space-y-2 rounded-xl border border-slate-800 bg-slate-900/40 p-4 lg:col-span-3">
              <div className="text-xs font-semibold text-amber-300">Risk Alerts</div>
              {summary.risk_alerts.map((r, i) => (
                <div key={i} className="text-xs leading-relaxed text-amber-200/90">
                  • {r}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Main Split: Conversational Analyst + Scored Recommendations */}
      <div className="grid gap-6 xl:grid-cols-12">
        {/* Conversational Growth Analyst */}
        <div className="flex h-[560px] flex-col rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5 xl:col-span-6">
          <div className="mb-3 flex items-center justify-between border-b border-slate-800 pb-3">
            <div className="flex items-center gap-2">
              <Bot className="h-4 w-4 text-cyan-400" />
              <div>
                <h2 className="text-sm font-semibold text-white">Conversational Growth Analyst</h2>
                <p className="text-[11px] text-slate-400">Multi-turn Q&amp;A grounded in live workspace metrics</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              {sessions.length > 0 && (
                <select
                  value={activeSession?.id || ""}
                  onChange={(e) => onSelectSession(e.target.value)}
                  className="max-w-[160px] rounded-lg border border-slate-800 bg-slate-900 px-2 py-1 text-[11px] text-slate-300"
                >
                  {sessions.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.title}
                    </option>
                  ))}
                </select>
              )}
              {canAct && (
                <button
                  type="button"
                  onClick={onNewChatSession}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1 text-[11px] text-slate-300 hover:bg-slate-800"
                >
                  <Plus className="h-3 w-3" />
                  New
                </button>
              )}
            </div>
          </div>

          <div className="flex-1 space-y-3 overflow-y-auto pr-1">
            {activeSession?.messages?.length ? (
              activeSession.messages.map((m) => (
                <div
                  key={m.id}
                  className={`rounded-2xl p-3.5 text-xs leading-relaxed ${
                    m.role === "user"
                      ? "ml-10 bg-emerald-500/15 text-emerald-100 ring-1 ring-emerald-500/30"
                      : "mr-6 border border-slate-800 bg-slate-900/70 text-slate-200"
                  }`}
                >
                  <div className="mb-1 flex items-center justify-between text-[10px] uppercase tracking-wider text-slate-400">
                    <span>{m.role === "user" ? "You" : "GrowthGPT Analyst"}</span>
                    <span>{m.model_used}</span>
                  </div>
                  <div className="whitespace-pre-wrap">{m.content}</div>
                </div>
              ))
            ) : (
              <div className="flex h-full flex-col items-center justify-center text-center text-xs text-slate-500">
                <MessageSquare className="mb-2 h-8 w-8 text-slate-700" />
                Ask GrowthGPT about your MRR, channel ROI, funnel bottlenecks, or churn cohorts.
              </div>
            )}
          </div>

          <div className="mt-3 space-y-2 border-t border-slate-800 pt-3">
            <div className="flex flex-wrap gap-1.5">
              {QUICK_PROMPTS.map((qp) => (
                <button
                  key={qp}
                  type="button"
                  disabled={!canAct || sendingChat}
                  onClick={() => handleSendChat(qp)}
                  className="rounded-full border border-slate-800 bg-slate-900/80 px-2.5 py-1 text-[11px] text-slate-300 transition hover:border-emerald-500/40 hover:text-emerald-300 disabled:opacity-50"
                >
                  {qp}
                </button>
              ))}
            </div>
            <div className="flex gap-2">
              <input
                type="text"
                disabled={!canAct || sendingChat}
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") handleSendChat();
                }}
                placeholder={
                  canAct
                    ? "Ask about CAC payback, pipeline velocity, or NRR..."
                    : "Viewer role: read-only access"
                }
                className="flex-1 rounded-xl border border-slate-800 bg-slate-900 px-3.5 py-2.5 text-xs text-white outline-none focus:border-emerald-500"
              />
              <button
                type="button"
                disabled={!canAct || sendingChat || !chatInput.trim()}
                onClick={() => handleSendChat()}
                className="inline-flex items-center gap-1.5 rounded-xl bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
              >
                <Send className="h-3.5 w-3.5" />
                Send
              </button>
            </div>
          </div>
        </div>

        {/* Scored Recommendation Engine */}
        <div className="flex h-[560px] flex-col rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5 xl:col-span-6">
          <div className="mb-3 flex items-center justify-between border-b border-slate-800 pb-3">
            <div>
              <h2 className="text-sm font-semibold text-white">Scored Recommendation Engine</h2>
              <p className="text-[11px] text-slate-400">
                ICE Priority = (Impact × Confidence / Effort) scaled to 100
              </p>
            </div>
            {canAct && (
              <button
                type="button"
                onClick={handleGenerateRecs}
                disabled={generatingRecs}
                className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-300 hover:bg-emerald-500/20 disabled:opacity-60"
              >
                <Sparkles className={`h-3.5 w-3.5 ${generatingRecs ? "animate-spin" : ""}`} />
                Generate Playbooks
              </button>
            )}
          </div>

          <div className="flex-1 space-y-3 overflow-y-auto pr-1">
            {recommendations.map((rec) => (
              <div
                key={rec.id}
                className="rounded-xl border border-slate-800 bg-slate-900/50 p-4"
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-md bg-cyan-500/15 px-2 py-0.5 text-[10px] font-semibold uppercase text-cyan-300">
                        {rec.category}
                      </span>
                      <span className="text-[11px] font-semibold text-emerald-400">
                        +${rec.expected_arr_lift.toLocaleString()} ARR Lift
                      </span>
                      <span className="text-[10px] text-slate-500">
                        I:{rec.impact_score} · C:{rec.confidence_score} · E:{rec.effort_score}
                      </span>
                    </div>
                    <h3 className="mt-1.5 text-xs font-semibold text-white">{rec.title}</h3>
                  </div>
                  <div className="shrink-0 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-1 text-center">
                    <div className="text-[10px] text-emerald-300">Score</div>
                    <div className="font-mono text-xs font-bold text-white">{rec.priority_score}</div>
                  </div>
                </div>

                <p className="mt-2 text-[11px] leading-relaxed text-slate-400">{rec.rationale}</p>

                <ul className="mt-2.5 space-y-1">
                  {rec.action_steps.map((step, idx) => (
                    <li key={idx} className="text-[11px] text-slate-300">
                      {idx + 1}. {step}
                    </li>
                  ))}
                </ul>

                <div className="mt-3 flex items-center justify-between border-t border-slate-800/80 pt-2.5">
                  <span className="text-[11px] text-slate-500">Status: {rec.status}</span>
                  {canAct && (
                    <select
                      value={rec.status}
                      onChange={(e) =>
                        handleStatusChange(
                          rec.id,
                          e.target.value as GrowthRecommendation["status"]
                        )
                      }
                      className="rounded-lg border border-slate-800 bg-[#0B1120] px-2.5 py-1 text-[11px] text-slate-200"
                    >
                      <option value="new">New</option>
                      <option value="in_progress">In Progress</option>
                      <option value="completed">Completed</option>
                      <option value="dismissed">Dismissed</option>
                    </select>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
