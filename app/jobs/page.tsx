"use client";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Plus, Users } from "lucide-react";
import clsx from "clsx";
import { getJobs } from "@/lib/api";
import { Topbar } from "@/components/shell/Topbar";

const statusCls: Record<string, string> = {
  open: "text-shortlist bg-shortlist-bg",
  on_hold: "text-review bg-review-bg",
  draft: "text-ink-2 bg-surface-2",
  closed: "text-ink-3 bg-surface-2",
};

export default function JobsPage() {
  const { data } = useQuery({ queryKey: ["jobs"], queryFn: getJobs });
  return (
    <div>
      <Topbar />
      <div className="mx-auto max-w-6xl px-5 py-6">
        <div className="mb-5 flex items-center justify-between">
          <div>
            <h1 className="text-xl font-semibold tracking-tight">Jobs</h1>
            <p className="text-sm text-ink-2">Open hiring requirements and their pipelines</p>
          </div>
          <Link href="/jobs/new" className="focusable inline-flex items-center gap-1.5 rounded-lg bg-accent px-3 py-2 text-sm font-medium text-white hover:opacity-90">
            <Plus size={15} /> New requirement
          </Link>
        </div>

        <div className="card divide-y divide-line">
          {data?.map((j) => (
            <Link key={j.id} href={`/jobs/${j.id}`} className="focusable flex items-center gap-4 px-5 py-4 hover:bg-surface-2">
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <span className="font-medium">{j.title}</span>
                  <span className={clsx("rounded-full px-2 py-0.5 text-2xs font-semibold capitalize", statusCls[j.status])}>
                    {j.status.replace("_", " ")}
                  </span>
                </div>
                <div className="text-2xs text-ink-3">{j.company_name} · opened {j.opened_days_ago}d ago</div>
              </div>
              <Metric label="Candidates" value={j.candidates} icon />
              <Metric label="Shortlisted" value={j.shortlisted} accent />
              <Metric label="Awaiting" value={j.awaiting} />
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}

function Metric({ label, value, accent, icon }: { label: string; value: number; accent?: boolean; icon?: boolean }) {
  return (
    <div className="w-20 text-right">
      <div className={clsx("num text-lg font-semibold", accent && "text-accent")}>
        {icon && <Users size={12} className="mr-1 inline text-ink-3" />}{value}
      </div>
      <div className="text-2xs text-ink-3">{label}</div>
    </div>
  );
}
