"use client";
import Link from "next/link";
import { ArrowUpRight, Clock, Mail, CalendarClock, Briefcase } from "lucide-react";
import { DashboardData } from "@/lib/types";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { DecisionBadge, SectionLabel } from "@/components/ui/Badge";

export function StatCards({ m }: { m: DashboardData["metrics"] }) {
  const items = [
    { label: "Pending screenings", value: m.pending_screenings, icon: Clock, href: "/candidates?stage=applied" },
    { label: "Awaiting response", value: m.awaiting_response, icon: Mail, href: "/candidates?awaiting=1" },
    { label: "Today's interviews", value: m.todays_interviews, icon: CalendarClock, href: "/interviews" },
    { label: "Open roles", value: m.open_roles, icon: Briefcase, href: "/jobs" },
  ];
  return (
    <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      {items.map((it) => (
        <Link key={it.label} href={it.href} className="card focusable group p-4 transition-shadow hover:shadow-pop">
          <div className="flex items-center justify-between">
            <it.icon size={16} className="text-ink-3" />
            <ArrowUpRight size={14} className="text-ink-3 opacity-0 transition-opacity group-hover:opacity-100" />
          </div>
          <div className="num mt-3 text-3xl font-semibold tracking-tight">{it.value}</div>
          <div className="mt-0.5 text-sm text-ink-2">{it.label}</div>
        </Link>
      ))}
    </div>
  );
}

export function Funnel({ data, shortlistRate, ttsHrs }: {
  data: DashboardData["funnel"]; shortlistRate: number; ttsHrs: number;
}) {
  const max = Math.max(...data.map((d) => d.count));
  return (
    <div className="card p-5">
      <div className="flex items-baseline justify-between">
        <SectionLabel>Hiring funnel</SectionLabel>
        <div className="flex gap-4 text-2xs text-ink-2">
          <span>Shortlist rate <span className="num font-semibold text-ink">{Math.round(shortlistRate * 100)}%</span></span>
          <span>Avg screen <span className="num font-semibold text-ink">{ttsHrs}h</span></span>
        </div>
      </div>
      <div className="space-y-2.5">
        {data.map((d, i) => (
          <div key={d.stage} className="flex items-center gap-3">
            <div className="w-24 shrink-0 text-sm text-ink-2">{d.stage}</div>
            <div className="h-7 flex-1 rounded-md bg-surface-2">
              <div
                className="flex h-7 items-center justify-end rounded-md px-2"
                style={{
                  width: `${Math.max(6, (d.count / max) * 100)}%`,
                  background: `color-mix(in srgb, var(--accent) ${100 - i * 13}%, white)`,
                }}
              >
                <span className="num text-2xs font-semibold text-white">{d.count}</span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function AIRecommendations({ items }: { items: DashboardData["ai_recommendations"] }) {
  return (
    <div className="card p-5">
      <SectionLabel>AI recommendations</SectionLabel>
      <div className="-mx-2">
        {items.map((r) => (
          <Link
            key={r.application_id}
            href={`/candidates/${r.application_id}`}
            className="focusable flex items-center gap-3 rounded-lg px-2 py-2 hover:bg-surface-2"
          >
            <ScoreRing score={r.score} size={40} stroke={4} />
            <div className="min-w-0 flex-1">
              <div className="truncate text-sm font-medium">{r.name}</div>
              <div className="truncate text-2xs text-ink-3">{r.role}</div>
            </div>
            <DecisionBadge decision={r.decision} />
          </Link>
        ))}
      </div>
    </div>
  );
}

export function TodayInterviews({ items }: { items: DashboardData["today_interviews"] }) {
  return (
    <div className="card p-5">
      <SectionLabel>Today's interviews</SectionLabel>
      <div className="space-y-1">
        {items.map((it, i) => (
          <div key={i} className="flex items-center gap-3 rounded-lg px-1 py-1.5">
            <div className="num w-12 shrink-0 text-sm font-semibold text-accent">{it.time}</div>
            <div className="min-w-0 flex-1">
              <div className="truncate text-sm font-medium">{it.name}</div>
              <div className="truncate text-2xs text-ink-3">{it.role}</div>
            </div>
            <div className="text-2xs text-ink-2">w/ {it.interviewer}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function RecentActivity({ items }: { items: DashboardData["recent_activity"] }) {
  return (
    <div className="card p-5">
      <SectionLabel>Recent activity</SectionLabel>
      <ul className="space-y-3">
        {items.map((a, i) => (
          <li key={i} className="flex gap-3 text-sm">
            <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full" style={{ background: a.actor === "AI" ? "var(--accent)" : "var(--text-3)" }} />
            <div className="flex-1">
              <span className={a.actor === "AI" ? "font-medium text-accent" : "font-medium"}>{a.actor}</span>{" "}
              <span className="text-ink-2">{a.action}</span>{" "}
              <span className="font-medium">{a.subject}</span>
              <div className="text-2xs text-ink-3">{a.when}</div>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
