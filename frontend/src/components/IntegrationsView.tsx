"use client";

import React, { useState } from "react";
import { CheckCircle2, Plug, RefreshCw, Shield, Trash2 } from "lucide-react";
import { api } from "@/lib/api";
import { CRMIntegration, CRMProviderInfo, RoleType } from "@/lib/types";

interface IntegrationsViewProps {
  token: string;
  workspaceId: string;
  role: RoleType;
  providers: CRMProviderInfo[];
  integrations: CRMIntegration[];
  onRefresh: () => Promise<void>;
}

export function IntegrationsView({
  token,
  workspaceId,
  role,
  providers,
  integrations,
  onRefresh,
}: IntegrationsViewProps) {
  const [busyProvider, setBusyProvider] = useState<string | null>(null);
  const [syncMessage, setSyncMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const canManage = role === "owner" || role === "admin";
  const canSync = role !== "viewer";

  const handleConnect = async (provider: string) => {
    setBusyProvider(provider);
    setError(null);
    setSyncMessage(null);
    try {
      const start = await api.startCrmOAuth(token, workspaceId, provider);
      if (start.mode === "live") {
        window.open(start.authorization_url, "_blank", "noopener,noreferrer");
      }
      await api.completeCrmOAuth(token, workspaceId, provider, start.state);
      await onRefresh();
      setSyncMessage(`Connected ${provider.toUpperCase()} via OAuth 2.0 (${start.mode} mode).`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "OAuth connection failed");
    } finally {
      setBusyProvider(null);
    }
  };

  const handleSync = async (integration: CRMIntegration) => {
    setBusyProvider(integration.id);
    setError(null);
    try {
      const res = await api.syncIntegration(token, workspaceId, integration.id);
      await onRefresh();
      setSyncMessage(
        `${res.summary} (+$${res.new_mrr_delta.toLocaleString()} MRR, +$${res.pipeline_delta.toLocaleString()} pipeline)`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "CRM sync failed");
    } finally {
      setBusyProvider(null);
    }
  };

  const handleDisconnect = async (integration: CRMIntegration) => {
    setBusyProvider(integration.id);
    setError(null);
    try {
      await api.disconnectIntegration(token, workspaceId, integration.id);
      await onRefresh();
      setSyncMessage(`Disconnected ${integration.provider}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Disconnect failed");
    } finally {
      setBusyProvider(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Extensible CRM OAuth Hub</h1>
        <p className="text-xs text-slate-400">
          Pluggable BaseCRMConnector OAuth 2.0 framework supporting Salesforce, HubSpot, and custom enterprise CRMs.
        </p>
      </div>

      {syncMessage && (
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-xs text-emerald-300">
          {syncMessage}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-300">
          {error}
        </div>
      )}

      <div className="grid gap-5 md:grid-cols-2">
        {providers.map((p) => {
          const connected = integrations.find((i) => i.provider === p.provider);
          const isBusy = busyProvider === p.provider || busyProvider === connected?.id;

          return (
            <div
              key={p.provider}
              className="flex flex-col justify-between rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5"
            >
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="rounded-md bg-slate-800 px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-300">
                        {p.category}
                      </span>
                      <span className="rounded-md bg-cyan-500/10 px-2 py-0.5 text-[10px] font-medium uppercase text-cyan-300">
                        OAuth {p.oauth_mode}
                      </span>
                    </div>
                    <h2 className="mt-2 text-base font-bold text-white">{p.display_name}</h2>
                  </div>
                  {connected ? (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2.5 py-1 text-[11px] font-semibold text-emerald-300">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Connected
                    </span>
                  ) : (
                    <span className="rounded-full bg-slate-800 px-2.5 py-1 text-[11px] text-slate-400">
                      Disconnected
                    </span>
                  )}
                </div>

                <p className="text-xs leading-relaxed text-slate-400">{p.description}</p>

                <div className="flex flex-wrap gap-1.5">
                  {p.default_scopes.map((sc) => (
                    <span
                      key={sc}
                      className="rounded-md border border-slate-800 bg-slate-900 px-2 py-0.5 font-mono text-[10px] text-slate-400"
                    >
                      {sc}
                    </span>
                  ))}
                </div>

                {connected && (
                  <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-3 text-xs">
                    <div className="flex justify-between">
                      <span className="text-slate-400">Account</span>
                      <span className="font-medium text-white">{connected.external_account_name}</span>
                    </div>
                    <div className="mt-1 flex justify-between">
                      <span className="text-slate-400">Token (masked)</span>
                      <span className="font-mono text-emerald-300">{connected.access_token_masked}</span>
                    </div>
                    <div className="mt-1 flex justify-between">
                      <span className="text-slate-400">Records Synced</span>
                      <span className="font-mono text-white">
                        {connected.synced_records.toLocaleString()}
                      </span>
                    </div>
                  </div>
                )}
              </div>

              <div className="mt-5 flex flex-wrap items-center gap-2 border-t border-slate-800/80 pt-4">
                {connected ? (
                  <>
                    {canSync && (
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() => handleSync(connected)}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-500 px-3.5 py-2 text-xs font-semibold text-slate-950 hover:bg-emerald-400 disabled:opacity-60"
                      >
                        <RefreshCw className={`h-3.5 w-3.5 ${isBusy ? "animate-spin" : ""}`} />
                        Sync Deals &amp; Revenue Now
                      </button>
                    )}
                    {canManage && (
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() => handleDisconnect(connected)}
                        className="inline-flex items-center gap-1.5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs font-medium text-rose-300 hover:bg-rose-500/20 disabled:opacity-60"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        Disconnect
                      </button>
                    )}
                  </>
                ) : (
                  <button
                    type="button"
                    disabled={!canManage || isBusy}
                    onClick={() => handleConnect(p.provider)}
                    className="inline-flex items-center gap-2 rounded-xl bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
                  >
                    <Plug className="h-3.5 w-3.5" />
                    {canManage ? `Connect ${p.display_name}` : "Admin Role Required"}
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>

      <div className="rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5 text-xs text-slate-400">
        <div className="flex items-center gap-2 font-semibold text-white">
          <Shield className="h-4 w-4 text-emerald-400" />
          Signed OAuth State &amp; Extensibility Architecture
        </div>
        <p className="mt-1.5 leading-relaxed">
          Each OAuth handshake generates an HMAC-SHA256 signed state binding <code className="text-slate-200">workspace_id</code>,{" "}
          <code className="text-slate-200">provider</code>, and <code className="text-slate-200">user_id</code>. New CRM connectors can be
          registered in <code className="text-emerald-300">app/integrations/registry.py</code> by subclassing{" "}
          <code className="text-emerald-300">BaseCRMConnector</code>.
        </p>
      </div>
    </div>
  );
}
