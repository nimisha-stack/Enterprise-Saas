"use client";
import { useEffect, useState } from "react";
import { Users, SlidersHorizontal, Zap, Plug, ScrollText } from "lucide-react";
import { Topbar } from "@/components/shell/Topbar";
import { SectionLabel } from "@/components/ui/Badge";
import {
  getAdminUsers, getWeights, saveWeights, getAutomations, saveAutomations,
  getIntegrations, getAudit, AdminUser, WeightsT, AutomationsT,
} from "@/lib/api";
import { componentLabels } from "@/lib/format";

const tabs = [
  { id: "team", label: "Team", icon: Users },
  { id: "weights", label: "Scoring weights", icon: SlidersHorizontal },
  { id: "automations", label: "Automations", icon: Zap },
  { id: "integrations", label: "Integrations", icon: Plug },
  { id: "audit", label: "AI audit", icon: ScrollText },
] as const;

export default function SettingsPage() {
  const [tab, setTab] = useState<(typeof tabs)[number]["id"]>("team");
  return (
    <div>
      <Topbar />
      <div className="mx-auto max-w-4xl px-5 py-6">
        <h1 className="mb-1 text-xl font-semibold tracking-tight">Admin</h1>
        <p className="mb-5 text-sm text-ink-2">Configure your team, the AI, and automations</p>

        <div className="mb-5 flex gap-1 border-b border-line">
          {tabs.map((t) => (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className="focusable -mb-px flex items-center gap-1.5 border-b-2 px-3 py-2 text-sm transition-colors"
              style={tab === t.id
                ? { borderColor: "var(--accent)", color: "var(--accent)", fontWeight: 500 }
                : { borderColor: "transparent", color: "var(--text-2)" }}
            >
              <t.icon size={15} /> {t.label}
            </button>
          ))}
        </div>

        {tab === "team" && <TeamTab />}
        {tab === "weights" && <WeightsTab />}
        {tab === "automations" && <AutomationsTab />}
        {tab === "integrations" && <IntegrationsTab />}
        {tab === "audit" && <AuditTab />}
      </div>
    </div>
  );
}

const roleCls: Record<string, string> = {
  admin: "text-accent bg-accent-weak", recruiter: "text-ink-2 bg-surface-2", hiring_manager: "text-review bg-review-bg",
};

function TeamTab() {
  const [users, setUsers] = useState<AdminUser[]>([]);
  useEffect(() => { getAdminUsers().then(setUsers); }, []);
  return (
    <div className="card divide-y divide-line">
      {users.map((u) => (
        <div key={u.id} className="flex items-center gap-3 px-4 py-3">
          <span className="grid h-8 w-8 place-items-center rounded-full bg-accent-weak text-2xs font-semibold text-accent">
            {u.full_name.split(" ").map((p) => p[0]).join("").slice(0, 2)}
          </span>
          <div className="min-w-0 flex-1">
            <div className="text-sm font-medium">{u.full_name}</div>
            <div className="text-2xs text-ink-3">{u.email}</div>
          </div>
          <span className={`rounded-full px-2 py-0.5 text-2xs font-semibold capitalize ${roleCls[u.role]}`}>
            {u.role.replace("_", " ")}
          </span>
          <span className="num text-2xs" style={{ color: u.is_active ? "var(--shortlist)" : "var(--text-3)" }}>
            {u.is_active ? "active" : "disabled"}
          </span>
        </div>
      ))}
    </div>
  );
}

function WeightsTab() {
  const [w, setW] = useState<WeightsT | null>(null);
  const [saved, setSaved] = useState(false);
  useEffect(() => { getWeights().then(setW); }, []);
  if (!w) return null;
  const components = Object.keys(componentLabels) as (keyof typeof componentLabels)[];
  const total = components.reduce((s, k) => s + (w[k as keyof WeightsT] as number), 0);

  return (
    <div className="card p-5">
      <SectionLabel>Component weights</SectionLabel>
      <div className="space-y-3">
        {components.map((k) => (
          <div key={k} className="flex items-center gap-3">
            <div className="w-36 shrink-0 text-sm text-ink-2">{componentLabels[k]}</div>
            <input
              type="range" min={0} max={40} step={1}
              value={w[k as keyof WeightsT] as number}
              onChange={(e) => setW({ ...w, [k]: Number(e.target.value) })}
              className="focusable flex-1 accent-[var(--accent)]"
            />
            <div className="num w-10 text-right text-sm font-semibold">{w[k as keyof WeightsT] as number}%</div>
          </div>
        ))}
      </div>
      <div className="mt-4 flex items-center justify-between border-t border-line pt-3">
        <span className="text-sm">
          Total <span className="num font-semibold" style={{ color: total === 100 ? "var(--shortlist)" : "var(--reject)" }}>{total}%</span>
          {total !== 100 && <span className="ml-2 text-2xs text-reject">must equal 100%</span>}
        </span>
        <button
          disabled={total !== 100}
          onClick={() => { saveWeights(w).catch(() => {}); setSaved(true); setTimeout(() => setSaved(false), 1500); }}
          className="focusable rounded-lg bg-accent px-3 py-1.5 text-2xs font-medium text-white disabled:opacity-40"
        >
          {saved ? "Saved" : "Save weights"}
        </button>
      </div>
    </div>
  );
}

const autoLabels: Record<keyof AutomationsT, { title: string; desc: string }> = {
  auto_shortlist_email: { title: "Auto shortlist email", desc: "Email candidates the moment the AI shortlists them" },
  auto_rejection_email: { title: "Auto rejection email", desc: "Send rejections without human review (off by default)" },
  auto_reminders: { title: "Auto reminders", desc: "Follow up after 2 business days with no reply" },
  auto_schedule: { title: "Auto schedule", desc: "Book the first matching slot automatically" },
};

function AutomationsTab() {
  const [a, setA] = useState<AutomationsT | null>(null);
  useEffect(() => { getAutomations().then(setA); }, []);
  if (!a) return null;
  return (
    <div className="card divide-y divide-line">
      {(Object.keys(autoLabels) as (keyof AutomationsT)[]).map((k) => (
        <div key={k} className="flex items-center justify-between px-4 py-3.5">
          <div>
            <div className="text-sm font-medium">{autoLabels[k].title}</div>
            <div className="text-2xs text-ink-3">{autoLabels[k].desc}</div>
          </div>
          <button
            role="switch" aria-checked={a[k]}
            onClick={() => { const next = { ...a, [k]: !a[k] }; setA(next); saveAutomations(next).catch(() => {}); }}
            className="focusable relative h-5 w-9 rounded-full transition-colors"
            style={{ background: a[k] ? "var(--accent)" : "var(--border-strong)" }}
          >
            <span className="absolute top-0.5 h-4 w-4 rounded-full bg-white transition-all" style={{ left: a[k] ? "1.125rem" : "0.125rem" }} />
          </button>
        </div>
      ))}
    </div>
  );
}

function IntegrationsTab() {
  const [items, setItems] = useState<Awaited<ReturnType<typeof getIntegrations>>>([]);
  useEffect(() => { getIntegrations().then(setItems); }, []);
  return (
    <div className="card divide-y divide-line">
      {items.map((i) => (
        <div key={i.id} className="flex items-center gap-3 px-4 py-3.5">
          <Plug size={16} className="text-ink-3" />
          <div className="flex-1">
            <div className="text-sm font-medium capitalize">{i.provider}</div>
            <div className="text-2xs text-ink-3">
              {i.last_synced_at ? `Last synced ${new Date(i.last_synced_at).toLocaleString()}` : "Never synced"}
            </div>
          </div>
          <span className="rounded-full bg-shortlist-bg px-2 py-0.5 text-2xs font-semibold text-shortlist">
            {i.is_active ? "connected" : "inactive"}
          </span>
        </div>
      ))}
      <div className="px-4 py-3 text-2xs text-ink-3">Greenhouse, Lever, and Workable connectors plug in here — no business-logic change.</div>
    </div>
  );
}

function AuditTab() {
  const [rows, setRows] = useState<Awaited<ReturnType<typeof getAudit>>>([]);
  useEffect(() => { getAudit().then(setRows); }, []);
  return (
    <div className="card p-5">
      <SectionLabel>AI decision log</SectionLabel>
      <div className="space-y-2">
        {rows.map((r, i) => (
          <div key={i} className="flex items-center gap-3 text-sm">
            <span className="num rounded bg-surface-2 px-1.5 py-0.5 text-2xs text-ink-2">{r.action}</span>
            <span className="flex-1 text-ink-2">{r.model}</span>
            <span className="num text-2xs text-ink-3">{r.prompt_version}</span>
            <span className="num text-2xs text-ink-3">{new Date(r.created_at).toLocaleTimeString()}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
