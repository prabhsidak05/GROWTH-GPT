"use client";

import React from "react";
import {
  BarChart3,
  Bot,
  Building2,
  Database,
  LayoutDashboard,
  LogOut,
  Plug,
  Plus,
  ShieldCheck,
  Users,
} from "lucide-react";
import { SystemHealth, User, Workspace } from "@/lib/types";

export type NavTab = "overview" | "analytics" | "copilot" | "integrations" | "team";

interface SidebarProps {
  user: User;
  workspaces: Workspace[];
  activeWorkspace: Workspace;
  activeTab: NavTab;
  health: SystemHealth | null;
  onSelectWorkspace: (ws: Workspace) => void;
  onCreateWorkspaceClick: () => void;
  onSelectTab: (tab: NavTab) => void;
  onLogout: () => void;
}

const NAV_ITEMS: { id: NavTab; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: "overview", label: "Executive Overview", icon: LayoutDashboard },
  { id: "analytics", label: "Revenue & Funnels", icon: BarChart3 },
  { id: "copilot", label: "AI Growth Copilot", icon: Bot },
  { id: "integrations", label: "CRM Integrations", icon: Plug },
  { id: "team", label: "Team, RBAC & Infra", icon: Users },
];

export function Sidebar({
  user,
  workspaces,
  activeWorkspace,
  activeTab,
  health,
  onSelectWorkspace,
  onCreateWorkspaceClick,
  onSelectTab,
  onLogout,
}: SidebarProps) {
  return (
    <aside className="flex w-full flex-col justify-between border-b border-slate-800/80 bg-[#080D1A] p-4 lg:min-h-screen lg:w-72 lg:border-b-0 lg:border-r">
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-400 to-cyan-500 font-bold text-slate-950 shadow-lg shadow-emerald-500/20">
              G
            </div>
            <div>
              <div className="text-sm font-bold tracking-tight text-white">GrowthGPT</div>
              <div className="text-[11px] text-slate-400">AI SaaS Intelligence</div>
            </div>
          </div>
          <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[10px] font-semibold uppercase text-emerald-300">
            {activeWorkspace.role}
          </span>
        </div>

        {/* Multi-tenant Workspace Switcher */}
        <div className="space-y-2 rounded-2xl border border-slate-800/80 bg-slate-900/50 p-3">
          <div className="flex items-center justify-between text-[11px] font-medium uppercase tracking-wider text-slate-400">
            <span className="flex items-center gap-1.5">
              <Building2 className="h-3.5 w-3.5 text-cyan-400" />
              Workspace
            </span>
            <button
              type="button"
              onClick={onCreateWorkspaceClick}
              className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] text-emerald-400 hover:bg-emerald-500/10"
            >
              <Plus className="h-3 w-3" />
              New
            </button>
          </div>
          <select
            value={activeWorkspace.id}
            onChange={(e) => {
              const found = workspaces.find((w) => w.id === e.target.value);
              if (found) onSelectWorkspace(found);
            }}
            className="w-full rounded-xl border border-slate-800 bg-[#0B1120] px-3 py-2 text-xs font-medium text-white outline-none focus:border-emerald-500"
          >
            {workspaces.map((ws) => (
              <option key={ws.id} value={ws.id}>
                {ws.name} ({ws.role})
              </option>
            ))}
          </select>
          <div className="flex items-center justify-between text-[11px] text-slate-500">
            <span>{activeWorkspace.industry}</span>
            <span className="uppercase">{activeWorkspace.plan_tier}</span>
          </div>
        </div>

        {/* Navigation */}
        <nav className="grid grid-cols-2 gap-1.5 sm:grid-cols-3 lg:grid-cols-1">
          {NAV_ITEMS.map((item) => {
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onSelectTab(item.id)}
                className={`flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-left text-xs font-medium transition ${
                  active
                    ? "bg-gradient-to-r from-emerald-500/15 to-cyan-500/10 text-emerald-300 ring-1 ring-emerald-500/30"
                    : "text-slate-400 hover:bg-slate-900 hover:text-slate-200"
                }`}
              >
                <item.icon className={`h-4 w-4 ${active ? "text-emerald-400" : "text-slate-500"}`} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      <div className="mt-6 space-y-3 border-t border-slate-800/80 pt-4">
        {health && (
          <div className="rounded-xl border border-slate-800/80 bg-slate-900/40 p-2.5 text-[11px]">
            <div className="flex items-center justify-between text-slate-300">
              <span className="flex items-center gap-1.5">
                <Database className="h-3.5 w-3.5 text-emerald-400" />
                DB Dialect
              </span>
              <span className="font-mono uppercase text-emerald-300">
                {health.database.configured_backend}
              </span>
            </div>
            <div className="mt-1 flex items-center justify-between text-slate-500">
              <span className="flex items-center gap-1.5">
                <ShieldCheck className="h-3.5 w-3.5 text-cyan-400" />
                OpenAI
              </span>
              <span>{health.openai_configured ? "Live GPT" : "Analytical Engine"}</span>
            </div>
          </div>
        )}

        <div className="flex items-center justify-between rounded-xl bg-slate-900/60 px-3 py-2">
          <div className="min-w-0">
            <div className="truncate text-xs font-medium text-white">{user.full_name}</div>
            <div className="truncate text-[11px] text-slate-500">{user.email}</div>
          </div>
          <button
            type="button"
            onClick={onLogout}
            title="Sign out"
            className="rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-800 hover:text-rose-400"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </aside>
  );
}
