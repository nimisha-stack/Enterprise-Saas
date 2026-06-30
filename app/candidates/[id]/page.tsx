"use client";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { ArrowLeft, MapPin, Building2, Clock } from "lucide-react";
import { getCandidate, getTimeline, getNotes } from "@/lib/api";
import { Topbar } from "@/components/shell/Topbar";
import { ScorePanel } from "@/components/candidate/ScorePanel";
import { ResumeViewer, Timeline, Notes } from "@/components/candidate/Panels";
import { Pill } from "@/components/ui/Badge";

export default function CandidatePage({ params }: { params: { id: string } }) {
  const id = params.id;
  const candidate = useQuery({ queryKey: ["candidate", id], queryFn: () => getCandidate(id) });
  const timeline = useQuery({ queryKey: ["timeline", id], queryFn: () => getTimeline(id) });
  const notes = useQuery({ queryKey: ["notes", id], queryFn: () => getNotes(id) });
  const c = candidate.data;

  return (
    <div>
      <Topbar />
      <div className="mx-auto max-w-6xl px-5 py-6">
        <Link href="/" className="focusable mb-4 inline-flex items-center gap-1.5 text-sm text-ink-2 hover:text-ink">
          <ArrowLeft size={15} /> Back to dashboard
        </Link>

        {c && (
          <>
            <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
              <div>
                <h1 className="text-xl font-semibold tracking-tight">{c.full_name}</h1>
                <div className="mt-1 text-sm text-ink-2">{c.job_title} · {c.company_name}</div>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {c.current_company && <Pill><Building2 size={11} className="mr-1" />{c.current_company}</Pill>}
                  {c.current_location && <Pill><MapPin size={11} className="mr-1" />{c.current_location}</Pill>}
                  {typeof c.notice_period_days === "number" && <Pill><Clock size={11} className="mr-1" />{c.notice_period_days}d notice</Pill>}
                  {typeof c.relevant_experience === "number" && <Pill>{c.relevant_experience}y relevant</Pill>}
                </div>
              </div>
            </div>

            <div className="grid gap-4 lg:grid-cols-5">
              <div className="space-y-4 lg:col-span-3">
                <ScorePanel c={c} />
                <ResumeViewer c={c} />
              </div>
              <div className="space-y-4 lg:col-span-2">
                {timeline.data && <Timeline events={timeline.data} />}
                {notes.data && <Notes initial={notes.data} />}
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
