"use client";
import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Play, Loader2 } from "lucide-react";
import clsx from "clsx";
import { getJob, getApplications, startScreening } from "@/lib/api";
import { Decision } from "@/lib/types";
import { Topbar } from "@/components/shell/Topbar";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { DecisionBadge, Pill, SectionLabel } from "@/components/ui/Badge";
import { scoreBand } from "@/lib/format";

const filters: { key: "all" | Decision; label: string }[] = [
  { key: "all", label: "All" },
  { key: "auto_shortlist", label: "Shortlist" },
  { key: "recruiter_review", label: "Review" },
  { key: "reject", label: "Reject" },
];

export default function JobDetailPage({ params }: { params: { id: string } }) {
  const id = params.id;
  const job = useQuery({ queryKey: ["job", id], queryFn: () => getJob(id) });
  const apps = useQuery({ queryKey: ["job-apps", id], queryFn: () => getApplications(id) });
  const [filter, setFilter] = useState<"all" | Decision>("all");
  const [screening, setScreening] = useState(false);

  const rows = (apps.data?.applications ?? []).filter(
    (a) => filter === "all" || (a.fit_score != null && scoreBand(a.fit_score) === filter),
  ).sort((a, b) => (b.fit_score ?? 0) - (a.fit_score ?? 0));

  async function runScreening() {
    setScreening(true);
    try { await startScreening(id); } catch {} finally { setTimeout(() => setScreening(false), 1200); }
  }

  return (
    <div>
      <Topbar />
      <div className="mx-auto max-w-5xl px-5 py-6">
        <Link href="/jobs" className="focusable mb-4 inline-flex items-center gap-1.5 text-sm text-ink-2 hover:text-ink">
          <ArrowLeft size={15} /> Jobs
        </Link>

        {job.data && (
          <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
            <div>
              <h1 className="text-xl font-semibold tracking-tight">{job.data.title}</h1>
              <div className="text-sm text-ink-2">{job.data.company_name}</div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {job.data.mandatory_skills.map((s) => <Pill key={s}>{s}</Pill>)}
                {job.data.min_experience != null && <Pill>{job.data.min_experience}y+ exp</Pill>}
                {job.data.max_notice_days != null && <Pill>≤{job.data.max_notice_days}d notice</Pill>}
                {job.data.locations.map((l) => <Pill key={l}>{l}</Pill>)}
              </div>
            </div>
            <button onClick={runScreening} disabled={screening}
              className="focusable inline-flex items-center gap-1.5 rounded-lg bg-accent px-3 py-2 text-sm font-medium text-white hover:opacity-90 disabled:opacity-60">
              {screening ? <Loader2 size={15} className="animate-spin" /> : <Play size={14} />}
              {screening ? "Screening…" : "Run screening"}
            </button>
          </div>
        )}

        <div className="card p-5">
          <div className="mb-3 flex items-center justify-between">
            <SectionLabel>Candidates</SectionLabel>
            <div className="flex gap-1">
              {filters.map((f) => (
                <button key={f.key} onClick={() => setFilter(f.key)}
                  className={clsx("focusable rounded-md px-2.5 py-1 text-2xs font-medium",
                    filter === f.key ? "bg-accent-weak text-accent" : "text-ink-2 hover:bg-surface-2")}>
                  {f.label}
                </button>
              ))}
            </div>
          </div>
          <div className="-mx-2">
            {rows.map((a) => (
              <Link key={a.id} href={`/candidates/${a.id}`}
                className="focusable flex items-center gap-3 rounded-lg px-2 py-2 hover:bg-surface-2">
                <ScoreRing score={a.fit_score ?? 0} size={38} stroke={4} />
                <div className="min-w-0 flex-1">
                  <div className="truncate text-sm font-medium">{a.candidate_name}</div>
                  <div className="truncate text-2xs text-ink-3 capitalize">{a.stage.replace("_", " ")}</div>
                </div>
                {a.ai_decision && <DecisionBadge decision={a.ai_decision} />}
              </Link>
            ))}
            {rows.length === 0 && <div className="px-2 py-8 text-center text-sm text-ink-3">No candidates in this band yet.</div>}
          </div>
        </div>
      </div>
    </div>
  );
}
