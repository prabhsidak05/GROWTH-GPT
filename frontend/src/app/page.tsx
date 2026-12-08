"use client";

import React, { useCallback, useEffect, useState } from "react";
import { X } from "lucide-react";
import { AiCopilotView } from "@/components/AiCopilotView";
import { AnalyticsView } from "@/components/AnalyticsView";
import { AuthScreen } from "@/components/AuthScreen";
import { IntegrationsView } from "@/components/IntegrationsView";
import { MetricIngestModal } from "@/components/MetricIngestModal";
import { OverviewDashboard } from "@/components/OverviewDashboard";
import { NavTab, Sidebar } from "@/components/Sidebar";
import { TeamSettingsView } from "@/components/TeamSettingsView";
import { api } from "@/lib/api";
import {
  AISummary,
  AuditLog,
  CRMIntegration,
  CRMProviderInfo,
  ChannelMetric,
  ChatSession,
  CohortRetention,
  FunnelStage,
  GrowthRecommendation,
  KPISummary,
  MetricSnapshot,
  SystemHealth,
  TokenPair,
  User,
  Workspace,
  WorkspaceMember,
} from "@/lib/types";

export default function HomePage() {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [activeWorkspace, setActiveWorkspace] = useState<Workspace | null>(null);
  const [activeTab, setActiveTab] = useState<NavTab>("overview");
  const [health, setHealth] = useState<SystemHealth | null>(null);

  const [kpis, setKpis] = useState<KPISummary | null>(null);
  const [snapshots, setSnapshots] = useState<MetricSnapshot[]>([]);
  const [channels, setChannels] = useState<ChannelMetric[]>([]);
  const [funnel, setFunnel] = useState<FunnelStage[]>([]);
  const [cohorts, setCohorts] = useState<CohortRetention[]>([]);
  const [summary, setSummary] = useState<AISummary | null>(null);
  const [recommendations, setRecommendations] = useState<GrowthRecommendation[]>([]);
  const [providers, setProviders] = useState<CRMProviderInfo[]>([]);
  const [integrations, setIntegrations] = useState<CRMIntegration[]>([]);
  const [members, setMembers] = useState<WorkspaceMember[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSession, setActiveSession] = useState<ChatSession | null>(null);

  const [loadingWorkspace, setLoadingWorkspace] = useState(false);
  const [refreshingAi, setRefreshingAi] = useState(false);
  const [showIngestModal, setShowIngestModal] = useState(false);
  const [showNewWsModal, setShowNewWsModal] = useState(false);
  const [newWsName, setNewWsName] = useState("");
  const [newWsIndustry, setNewWsIndustry] = useState("B2B SaaS");
  const [newWsTarget, setNewWsTarget] = useState("200000");

  useEffect(() => {
    api.health().then(setHealth).catch(() => null);
    const savedToken = localStorage.getItem("growthgpt_token");
    const savedUser = localStorage.getItem("growthgpt_user");
    if (savedToken && savedUser) {
      setToken(savedToken);
      try {
        setUser(JSON.parse(savedUser));
      } catch {
        localStorage.removeItem("growthgpt_token");
      }
    }
  }, []);

  const loadWorkspaceData = useCallback(
    async (authToken: string, ws: Workspace) => {
      setLoadingWorkspace(true);
      try {
        const [
          kpiRes,
          tsRes,
          chRes,
          fnRes,
          cohRes,
          sumRes,
          recRes,
          provRes,
          intRes,
          memRes,
          sessRes,
        ] = await Promise.all([
          api.getKPIs(authToken, ws.id),
          api.getTimeseries(authToken, ws.id),
          api.getChannels(authToken, ws.id),
          api.getFunnel(authToken, ws.id),
          api.getCohorts(authToken, ws.id),
          api.getAISummary(authToken, ws.id),
          api.listRecommendations(authToken, ws.id),
          api.listProviders(authToken, ws.id),
          api.listIntegrations(authToken, ws.id),
          api.listMembers(authToken, ws.id),
          api.listChatSessions(authToken, ws.id),
        ]);

        setKpis(kpiRes);
        setSnapshots(tsRes);
        setChannels(chRes);
        setFunnel(fnRes);
        setCohorts(cohRes);
        setSummary(sumRes);
        setRecommendations(recRes);
        setProviders(provRes);
        setIntegrations(intRes);
        setMembers(memRes);
        setSessions(sessRes);

        if (sessRes.length > 0) {
          const detail = await api.getChatSession(authToken, ws.id, sessRes[0].id);
          setActiveSession(detail);
        } else {
          setActiveSession(null);
        }

        if (ws.role === "owner" || ws.role === "admin") {
          const logs = await api.listAuditLogs(authToken, ws.id);
          setAuditLogs(logs);
        } else {
          setAuditLogs([]);
        }
      } finally {
        setLoadingWorkspace(false);
      }
    },
    []
  );

  useEffect(() => {
    if (!token) return;
    api
      .listWorkspaces(token)
      .then((wsList) => {
        setWorkspaces(wsList);
        if (wsList.length > 0) {
          setActiveWorkspace((prev) => {
            const match = prev ? wsList.find((w) => w.id === prev.id) : null;
            return match || wsList[0];
          });
        }
      })
      .catch(() => {
        setToken(null);
        setUser(null);
        localStorage.removeItem("growthgpt_token");
        localStorage.removeItem("growthgpt_user");
      });
  }, [token]);

  useEffect(() => {
    if (token && activeWorkspace) {
      loadWorkspaceData(token, activeWorkspace);
    }
  }, [token, activeWorkspace, loadWorkspaceData]);

  const handleAuthenticated = (pair: TokenPair) => {
    localStorage.setItem("growthgpt_token", pair.access_token);
    localStorage.setItem("growthgpt_user", JSON.stringify(pair.user));
    setToken(pair.access_token);
    setUser(pair.user);
  };

  const handleLogout = () => {
    localStorage.removeItem("growthgpt_token");
    localStorage.removeItem("growthgpt_user");
    setToken(null);
    setUser(null);
    setWorkspaces([]);
    setActiveWorkspace(null);
  };

  const handleRegenerateSummary = async () => {
    if (!token || !activeWorkspace) return;
    setRefreshingAi(true);
    try {
      const updated = await api.generateAISummary(token, activeWorkspace.id, "overall");
      setSummary(updated);
    } finally {
      setRefreshingAi(false);
    }
  };

  const handleCreateWorkspace = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !newWsName.trim()) return;
    const created = await api.createWorkspace(token, {
      name: newWsName.trim(),
      industry: newWsIndustry.trim() || "B2B SaaS",
      target_mrr: Number(newWsTarget) || 150000,
    });
    const wsList = await api.listWorkspaces(token);
    setWorkspaces(wsList);
    setActiveWorkspace(created);
    setNewWsName("");
    setShowNewWsModal(false);
  };

  if (!token || !user) {
    return <AuthScreen onAuthenticated={handleAuthenticated} />;
  }

  if (!activeWorkspace || !kpis) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#060913] text-sm text-slate-400">
        Loading workspace telemetry...
      </div>
    );
  }

  return (
    <div className="flex min-h-screen flex-col bg-[#060913] lg:flex-row">
      <Sidebar
        user={user}
        workspaces={workspaces}
        activeWorkspace={activeWorkspace}
        activeTab={activeTab}
        health={health}
        onSelectWorkspace={(ws) => setActiveWorkspace(ws)}
        onCreateWorkspaceClick={() => setShowNewWsModal(true)}
        onSelectTab={setActiveTab}
        onLogout={handleLogout}
      />

      <main className="flex-1 overflow-y-auto p-5 lg:p-8">
        {loadingWorkspace && (
          <div className="mb-4 rounded-xl border border-slate-800 bg-slate-900/70 px-3.5 py-2 text-xs text-slate-400">
            Syncing workspace telemetry...
          </div>
        )}

        {activeTab === "overview" && (
          <OverviewDashboard
            kpis={kpis}
            snapshots={snapshots}
            channels={channels}
            summary={summary}
            recommendations={recommendations}
            role={activeWorkspace.role}
            refreshingAi={refreshingAi}
            onRegenerateSummary={handleRegenerateSummary}
            onOpenIngestModal={() => setShowIngestModal(true)}
            onGoToCopilot={() => setActiveTab("copilot")}
          />
        )}

        {activeTab === "analytics" && (
          <AnalyticsView
            kpis={kpis}
            snapshots={snapshots}
            channels={channels}
            funnel={funnel}
            cohorts={cohorts}
            role={activeWorkspace.role}
            onOpenIngestModal={() => setShowIngestModal(true)}
          />
        )}

        {activeTab === "copilot" && (
          <AiCopilotView
            token={token}
            workspaceId={activeWorkspace.id}
            role={activeWorkspace.role}
            summary={summary}
            recommendations={recommendations}
            sessions={sessions}
            activeSession={activeSession}
            onSummaryUpdated={setSummary}
            onRecommendationsUpdated={setRecommendations}
            onSelectSession={async (sid) => {
              const detail = await api.getChatSession(token, activeWorkspace.id, sid);
              setActiveSession(detail);
            }}
            onNewChatSession={() => setActiveSession(null)}
            onChatSent={async (sid) => {
              const [sessList, detail] = await Promise.all([
                api.listChatSessions(token, activeWorkspace.id),
                api.getChatSession(token, activeWorkspace.id, sid),
              ]);
              setSessions(sessList);
              setActiveSession(detail);
            }}
          />
        )}

        {activeTab === "integrations" && (
          <IntegrationsView
            token={token}
            workspaceId={activeWorkspace.id}
            role={activeWorkspace.role}
            providers={providers}
            integrations={integrations}
            onRefresh={() => loadWorkspaceData(token, activeWorkspace)}
          />
        )}

        {activeTab === "team" && (
          <TeamSettingsView
            token={token}
            workspace={activeWorkspace}
            members={members}
            auditLogs={auditLogs}
            health={health}
            onRefresh={async () => {
              const wsList = await api.listWorkspaces(token);
              setWorkspaces(wsList);
              const updated = wsList.find((w) => w.id === activeWorkspace.id) || activeWorkspace;
              setActiveWorkspace(updated);
              await loadWorkspaceData(token, updated);
            }}
          />
        )}
      </main>

      {showIngestModal && (
        <MetricIngestModal
          token={token}
          workspaceId={activeWorkspace.id}
          onClose={() => setShowIngestModal(false)}
          onSuccess={() => loadWorkspaceData(token, activeWorkspace)}
        />
      )}

      {showNewWsModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-[#0B1120] p-6">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-base font-semibold text-white">Create New Tenant Workspace</h3>
              <button
                type="button"
                onClick={() => setShowNewWsModal(false)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <form onSubmit={handleCreateWorkspace} className="space-y-3 text-xs">
              <div>
                <label className="mb-1 block text-slate-400">Workspace Name</label>
                <input
                  type="text"
                  required
                  value={newWsName}
                  onChange={(e) => setNewWsName(e.target.value)}
                  placeholder="Nova Data Systems"
                  className="w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-2.5 text-white"
                />
              </div>
              <div>
                <label className="mb-1 block text-slate-400">Industry</label>
                <input
                  type="text"
                  value={newWsIndustry}
                  onChange={(e) => setNewWsIndustry(e.target.value)}
                  className="w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-2.5 text-white"
                />
              </div>
              <div>
                <label className="mb-1 block text-slate-400">Target MRR (USD)</label>
                <input
                  type="number"
                  value={newWsTarget}
                  onChange={(e) => setNewWsTarget(e.target.value)}
                  className="w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-2.5 text-white"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowNewWsModal(false)}
                  className="rounded-xl border border-slate-800 px-4 py-2 text-slate-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="rounded-xl bg-emerald-500 px-4 py-2 font-semibold text-slate-950 hover:bg-emerald-400"
                >
                  Create Workspace
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
