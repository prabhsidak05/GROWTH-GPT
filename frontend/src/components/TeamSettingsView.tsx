"use client";

import React, { useState } from "react";
import { Database, ShieldCheck, Trash2, UserPlus } from "lucide-react";
import { api } from "@/lib/api";
import { AuditLog, RoleType, SystemHealth, Workspace, WorkspaceMember } from "@/lib/types";

interface TeamSettingsViewProps {
  token: string;
  workspace: Workspace;
  members: WorkspaceMember[];
  auditLogs: AuditLog[];
  health: SystemHealth | null;
  onRefresh: () => Promise<void>;
}

export function TeamSettingsView({
  token,
  workspace,
  members,
  auditLogs,
  health,
  onRefresh,
}: TeamSettingsViewProps) {
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteName, setInviteName] = useState("");
  const [inviteRole, setInviteRole] = useState<RoleType>("analyst");
  const [targetMrr, setTargetMrr] = useState(String(workspace.target_mrr));
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const isAdmin = workspace.role === "owner" || workspace.role === "admin";

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      await api.inviteMember(token, workspace.id, {
        email: inviteEmail,
        full_name: inviteName || undefined,
        role: inviteRole,
      });
      setInviteEmail("");
      setInviteName("");
      await onRefresh();
      setMessage("Team member added to workspace.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invite failed");
    } finally {
      setBusy(false);
    }
  };

  const handleRoleUpdate = async (memberId: string, role: RoleType) => {
    setError(null);
    try {
      await api.updateMemberRole(token, workspace.id, memberId, role);
      await onRefresh();
      setMessage("Updated member RBAC role.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Role update failed");
    }
  };

  const handleRemove = async (memberId: string) => {
    setError(null);
    try {
      await api.removeMember(token, workspace.id, memberId);
      await onRefresh();
      setMessage("Removed member from workspace.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Remove failed");
    }
  };

  const handleUpdateTarget = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.updateWorkspace(token, workspace.id, { target_mrr: Number(targetMrr) });
      await onRefresh();
      setMessage("Workspace target MRR updated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Team RBAC, Governance &amp; Infrastructure</h1>
        <p className="text-xs text-slate-400">
          Workspace-scoped access control, audit trail, and database-agnostic SQLAlchemy runtime telemetry.
        </p>
      </div>

      {message && (
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-300">
          {message}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-300">
          {error}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5 lg:col-span-7">
          <h2 className="mb-3 text-sm font-semibold text-white">Workspace Members ({members.length})</h2>
          <div className="space-y-2.5">
            {members.map((m) => (
              <div
                key={m.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900/50 px-3.5 py-2.5 text-xs"
              >
                <div>
                  <div className="font-semibold text-white">{m.full_name}</div>
                  <div className="text-[11px] text-slate-400">{m.email}</div>
                </div>
                <div className="flex items-center gap-2">
                  {isAdmin && m.role !== "owner" ? (
                    <>
                      <select
                        value={m.role}
                        onChange={(e) => handleRoleUpdate(m.id, e.target.value as RoleType)}
                        className="rounded-lg border border-slate-800 bg-[#0B1120] px-2.5 py-1 text-[11px] text-slate-200"
                      >
                        <option value="admin">admin</option>
                        <option value="analyst">analyst</option>
                        <option value="viewer">viewer</option>
                      </select>
                      <button
                        type="button"
                        onClick={() => handleRemove(m.id)}
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-rose-400"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </>
                  ) : (
                    <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-[11px] font-semibold uppercase text-emerald-300">
                      {m.role}
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>

          {isAdmin && (
            <form onSubmit={handleInvite} className="mt-5 space-y-3 border-t border-slate-800 pt-4">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-200">
                <UserPlus className="h-3.5 w-3.5 text-emerald-400" />
                Invite Team Member
              </div>
              <div className="grid gap-2.5 sm:grid-cols-3">
                <input
                  type="email"
                  required
                  placeholder="teammate@company.com"
                  value={inviteEmail}
                  onChange={(e) => setInviteEmail(e.target.value)}
                  className="rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-xs text-white"
                />
                <input
                  type="text"
                  placeholder="Full Name"
                  value={inviteName}
                  onChange={(e) => setInviteName(e.target.value)}
                  className="rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-xs text-white"
                />
                <select
                  value={inviteRole}
                  onChange={(e) => setInviteRole(e.target.value as RoleType)}
                  className="rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-xs text-white"
                >
                  <option value="admin">admin</option>
                  <option value="analyst">analyst</option>
                  <option value="viewer">viewer</option>
                </select>
              </div>
              <button
                type="submit"
                disabled={busy}
                className="rounded-xl bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-emerald-400 disabled:opacity-50"
              >
                Add Member
              </button>
            </form>
          )}
        </div>

        <div className="space-y-5 lg:col-span-5">
          <div className="rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5">
            <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
              <Database className="h-4 w-4 text-cyan-400" />
              Database-Agnostic Runtime
            </div>
            {health && (
              <div className="space-y-2 text-xs">
                <div className="flex justify-between">
                  <span className="text-slate-400">Active Backend</span>
                  <span className="font-mono uppercase text-emerald-300">
                    {health.database.configured_backend}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">SQLAlchemy Dialect / Driver</span>
                  <span className="font-mono text-slate-200">
                    {health.database.sqlalchemy_dialect} ({health.database.driver})
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Supported Backends</span>
                  <span className="font-mono text-cyan-300">
                    {health.database.supported_backends.join(", ")}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Supabase Adapter</span>
                  <span className="font-mono text-slate-200">{health.supabase.mode}</span>
                </div>
              </div>
            )}
          </div>

          {isAdmin && (
            <form
              onSubmit={handleUpdateTarget}
              className="rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5"
            >
              <div className="mb-2 flex items-center gap-2 text-sm font-semibold text-white">
                <ShieldCheck className="h-4 w-4 text-emerald-400" />
                Workspace Target MRR
              </div>
              <div className="flex gap-2">
                <input
                  type="number"
                  value={targetMrr}
                  onChange={(e) => setTargetMrr(e.target.value)}
                  className="flex-1 rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-xs text-white"
                />
                <button
                  type="submit"
                  className="rounded-xl bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400"
                >
                  Update
                </button>
              </div>
            </form>
          )}
        </div>
      </div>

      {/* Audit Log */}
      {isAdmin && (
        <div className="rounded-2xl border border-slate-800/80 bg-[#0B1120] p-5">
          <h2 className="mb-3 text-sm font-semibold text-white">Workspace Audit Trail</h2>
          <div className="max-h-64 overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="py-2 pr-4">Action</th>
                  <th className="py-2 pr-4">Resource</th>
                  <th className="py-2 pr-4">Details</th>
                  <th className="py-2">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {auditLogs.map((log) => (
                  <tr key={log.id}>
                    <td className="py-2 pr-4 font-mono text-emerald-300">{log.action}</td>
                    <td className="py-2 pr-4 text-slate-300">{log.resource_type}</td>
                    <td className="py-2 pr-4 font-mono text-[11px] text-slate-400">
                      {JSON.stringify(log.details_json)}
                    </td>
                    <td className="py-2 text-slate-500">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
