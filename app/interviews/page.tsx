"use client";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { format } from "date-fns";
import { CalendarClock, Check, Plus, X } from "lucide-react";
import clsx from "clsx";
import { getInterviews, getSchedulable, bookInterview } from "@/lib/api";
import { SchedulableCandidate } from "@/lib/types";
import { Topbar } from "@/components/shell/Topbar";
import { SectionLabel } from "@/components/ui/Badge";

function overlaps(slot: { start: string; end: string }, windows: { start: string; end: string }[], minutes: number) {
  const s = new Date(slot.start).getTime();
  const need = minutes * 60_000;
  return windows.some((w) => {
    const ws = new Date(w.start).getTime(), we = new Date(w.end).getTime();
    return s >= ws && s + need <= we;
  });
}

export default function InterviewsPage() {
  const interviews = useQuery({ queryKey: ["interviews"], queryFn: getInterviews });
  const schedulable = useQuery({ queryKey: ["schedulable"], queryFn: getSchedulable });
  const [selected, setSelected] = useState<SchedulableCandidate | null>(null);
  const [windows, setWindows] = useState<{ start: string; end: string }[]>([]);
  const [booked, setBooked] = useState<string | null>(null);

  const matchedSlotId = selected
    ? selected.slots.find((sl) => overlaps(sl, windows, 45))?.id ?? null
    : null;

  async function confirm() {
    if (!selected || !matchedSlotId) return;
    try { await bookInterview(selected.application_id, { interviewer_id: "intv1", interviewer_windows: windows }); } catch {}
    const slot = selected.slots.find((s) => s.id === matchedSlotId)!;
    setBooked(format(new Date(slot.start), "EEE d MMM, h:mm a"));
  }

  return (
    <div>
      <Topbar />
      <div className="mx-auto max-w-5xl px-5 py-6">
        <h1 className="mb-1 text-xl font-semibold tracking-tight">Interviews</h1>
        <p className="mb-5 text-sm text-ink-2">Upcoming interviews and candidates ready to schedule</p>

        <div className="grid gap-4 lg:grid-cols-2">
          <div className="card p-5">
            <SectionLabel>Upcoming</SectionLabel>
            <div className="space-y-1">
              {interviews.data?.map((iv) => (
                <div key={iv.id} className="flex items-center gap-3 rounded-lg px-1 py-2">
                  <div className="grid h-9 w-9 place-items-center rounded-lg bg-accent-weak text-accent">
                    <CalendarClock size={16} />
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="truncate text-sm font-medium">{iv.candidate_name}</div>
                    <div className="truncate text-2xs text-ink-3">{iv.role} · w/ {iv.interviewer}</div>
                  </div>
                  <div className="text-right">
                    <div className="num text-sm font-medium">{format(new Date(iv.starts_at), "h:mm a")}</div>
                    <div className="text-2xs text-ink-3">{format(new Date(iv.starts_at), "d MMM")}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="card p-5">
            <SectionLabel>Schedule an interview</SectionLabel>
            {booked ? (
              <div className="rounded-lg bg-shortlist-bg px-4 py-6 text-center">
                <Check size={22} className="mx-auto text-shortlist" />
                <div className="mt-2 text-sm font-medium">Interview booked</div>
                <div className="num text-2xs text-ink-2">{selected?.candidate_name} · {booked}</div>
                <button onClick={() => { setBooked(null); setSelected(null); setWindows([]); }}
                  className="focusable mt-3 text-2xs font-medium text-accent">Schedule another</button>
              </div>
            ) : !selected ? (
              <div className="-mx-1">
                {schedulable.data?.map((c) => (
                  <button key={c.application_id} onClick={() => setSelected(c)}
                    className="focusable flex w-full items-center justify-between rounded-lg px-2 py-2 text-left hover:bg-surface-2">
                    <div>
                      <div className="text-sm font-medium">{c.candidate_name}</div>
                      <div className="text-2xs text-ink-3">{c.role} · {c.slots.length} slots offered</div>
                    </div>
                    <span className="text-2xs text-accent">Schedule →</span>
                  </button>
                ))}
                {!schedulable.data?.length && <div className="py-6 text-center text-sm text-ink-3">No one awaiting scheduling.</div>}
              </div>
            ) : (
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <div className="text-sm font-medium">{selected.candidate_name}</div>
                  <button onClick={() => { setSelected(null); setWindows([]); }} className="focusable text-ink-3 hover:text-ink"><X size={15} /></button>
                </div>
                <div>
                  <div className="eyebrow mb-1.5">Candidate offered</div>
                  <div className="space-y-1">
                    {selected.slots.map((s) => (
                      <div key={s.id} className={clsx("num rounded-md px-2 py-1 text-2xs",
                        s.id === matchedSlotId ? "bg-shortlist-bg text-shortlist font-semibold" : "bg-surface-2 text-ink-2")}>
                        {format(new Date(s.start), "EEE d MMM, h:mm a")} – {format(new Date(s.end), "h:mm a")}
                        {s.id === matchedSlotId && " · match"}
                      </div>
                    ))}
                  </div>
                </div>
                <div>
                  <div className="eyebrow mb-1.5">Interviewer availability</div>
                  {windows.map((w, i) => (
                    <div key={i} className="mb-1.5 flex items-center gap-1.5">
                      <input type="datetime-local" value={w.start} onChange={(e) => setWindows(windows.map((x, j) => j === i ? { ...x, start: e.target.value } : x))}
                        className="focusable h-8 flex-1 rounded-md border border-line bg-surface px-2 text-2xs num" />
                      <span className="text-ink-3">→</span>
                      <input type="datetime-local" value={w.end} onChange={(e) => setWindows(windows.map((x, j) => j === i ? { ...x, end: e.target.value } : x))}
                        className="focusable h-8 flex-1 rounded-md border border-line bg-surface px-2 text-2xs num" />
                    </div>
                  ))}
                  <button onClick={() => setWindows([...windows, { start: "", end: "" }])}
                    className="focusable inline-flex items-center gap-1 text-2xs text-ink-2 hover:text-ink"><Plus size={12} /> Add window</button>
                </div>
                <button onClick={confirm} disabled={!matchedSlotId}
                  className="focusable w-full rounded-lg bg-accent py-2 text-sm font-medium text-white hover:opacity-90 disabled:opacity-50">
                  {matchedSlotId ? "Book matched slot" : "No slot fits — adjust availability"}
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
