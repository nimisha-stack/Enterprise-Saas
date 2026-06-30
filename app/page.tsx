"use client";
import { useQuery } from "@tanstack/react-query";
import { getDashboard } from "@/lib/api";
import { Topbar } from "@/components/shell/Topbar";
import {
  StatCards, Funnel, AIRecommendations, TodayInterviews, RecentActivity,
} from "@/components/dashboard/Sections";

export default function DashboardPage() {
  const { data, isLoading } = useQuery({ queryKey: ["dashboard"], queryFn: getDashboard });

  return (
    <div>
      <Topbar notifications={data?.notifications.length ?? 0} />
      <div className="mx-auto max-w-6xl px-5 py-6">
        <div className="mb-5">
          <h1 className="text-xl font-semibold tracking-tight">Good morning, Pankaj</h1>
          <p className="text-sm text-ink-2">
            {isLoading ? "Loading your pipeline…" :
              `${data?.metrics.pending_screenings} candidates screened overnight · ${data?.metrics.awaiting_response} awaiting reply`}
          </p>
        </div>

        {data && (
          <div className="space-y-4">
            <StatCards m={data.metrics} />
            <div className="grid gap-4 lg:grid-cols-3">
              <div className="space-y-4 lg:col-span-2">
                <Funnel data={data.funnel} shortlistRate={data.metrics.shortlist_rate} ttsHrs={data.metrics.avg_time_to_screen_hrs} />
                <AIRecommendations items={data.ai_recommendations} />
              </div>
              <div className="space-y-4">
                <TodayInterviews items={data.today_interviews} />
                <RecentActivity items={data.recent_activity} />
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
