"use client";
import { useQuery } from "@tanstack/react-query";
import { getAnalytics } from "@/lib/api";
import { Topbar } from "@/components/shell/Topbar";
import { SectionLabel } from "@/components/ui/Badge";
import { Donut, LineChart, GroupedBars } from "@/components/ui/Charts";
import { decisionMeta } from "@/lib/format";

export default function AnalyticsPage() {
  const { data } = useQuery({ queryKey: ["analytics"], queryFn: getAnalytics });
  return (
    <div>
      <Topbar />
      <div className="mx-auto max-w-6xl px-5 py-6">
        <h1 className="mb-1 text-xl font-semibold tracking-tight">Analytics</h1>
        <p className="mb-5 text-sm text-ink-2">How the agent is performing across your pipeline</p>

        {data && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
              {data.kpis.map((k) => (
                <div key={k.label} className="card p-4">
                  <div className="text-sm text-ink-2">{k.label}</div>
                  <div className="mt-2 flex items-baseline gap-2">
                    <span className="num text-2xl font-semibold tracking-tight">{k.value}</span>
                    {k.delta && <span className="num text-2xs font-semibold text-shortlist">{k.delta}</span>}
                  </div>
                </div>
              ))}
            </div>

            <div className="grid gap-4 lg:grid-cols-2">
              <div className="card p-5">
                <SectionLabel>Time to screen (hours/day)</SectionLabel>
                <LineChart points={data.time_to_screen.map((d) => ({ x: d.day, y: d.hours }))} />
              </div>
              <div className="card p-5">
                <SectionLabel>AI decision mix</SectionLabel>
                <Donut data={data.decision_mix.map((d) => ({
                  label: decisionMeta[d.decision].label, value: d.count, color: decisionMeta[d.decision].band,
                }))} />
              </div>
            </div>

            <div className="card p-5">
              <SectionLabel>Screened vs shortlisted by role</SectionLabel>
              <GroupedBars data={data.by_role} />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
