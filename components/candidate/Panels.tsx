"use client";
import { useState } from "react";
import { formatDistanceToNow, format } from "date-fns";
import { FileText, MessageSquarePlus } from "lucide-react";
import { CandidateDetail, Note, TimelineEvent } from "@/lib/types";
import { SectionLabel } from "@/components/ui/Badge";

export function ResumeViewer({ c }: { c: CandidateDetail }) {
  return (
    <div className="card overflow-hidden">
      <div className="flex items-center gap-2 border-b border-line px-5 py-3">
        <FileText size={15} className="text-ink-3" />
        <span className="eyebrow">Résumé</span>
      </div>
      <pre className="max-h-[28rem] overflow-y-auto whitespace-pre-wrap px-5 py-4 font-sans text-sm leading-relaxed text-ink-2">
        {c.resume_text}
      </pre>
    </div>
  );
}

const stageColor: Record<string, string> = {
  applied: "var(--text-3)", screened: "var(--accent)", shortlisted: "var(--shortlist)",
  email_shortlisted: "var(--accent)", availability_submitted: "var(--review)",
  interview_scheduled: "var(--shortlist)", rejected: "var(--reject)", override: "var(--review)",
};

const stageLabel: Record<string, string> = {
  applied: "Applied", screened: "Screened by AI", shortlisted: "Shortlisted",
  email_shortlisted: "Shortlist email sent", availability_submitted: "Availability received",
  interview_scheduled: "Interview scheduled", rejected: "Rejected", override: "Recruiter override",
};

export function Timeline({ events }: { events: TimelineEvent[] }) {
  return (
    <div className="card p-5">
      <SectionLabel>Activity timeline</SectionLabel>
      <ol className="relative ml-1 border-l border-line">
        {events.map((e) => (
          <li key={e.id} className="mb-4 ml-4 last:mb-0">
            <span
              className="absolute -left-[5px] mt-1 h-2.5 w-2.5 rounded-full ring-4 ring-surface"
              style={{ background: stageColor[e.event_type] ?? "var(--text-3)" }}
            />
            <div className="text-sm font-medium">{stageLabel[e.event_type] ?? e.event_type}</div>
            <div className="text-2xs text-ink-3">
              {e.actor_type} · {format(new Date(e.created_at), "d MMM, h:mm a")}
              {typeof e.detail?.score === "number" && <span className="num"> · score {e.detail.score as number}</span>}
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}

export function Notes({ initial }: { initial: Note[] }) {
  const [notes, setNotes] = useState<Note[]>(initial);
  const [draft, setDraft] = useState("");

  function add() {
    if (!draft.trim()) return;
    setNotes([{ id: crypto.randomUUID(), author: "P. Rai", body: draft.trim(), created_at: new Date().toISOString() }, ...notes]);
    setDraft("");
  }

  return (
    <div className="card p-5">
      <SectionLabel>Recruiter notes</SectionLabel>
      <div className="mb-3">
        <textarea
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Add a note about this candidate…"
          rows={2}
          className="focusable w-full resize-none rounded-lg border border-line bg-surface px-3 py-2 text-sm placeholder:text-ink-3"
        />
        <button
          onClick={add}
          className="focusable mt-2 flex items-center gap-1.5 rounded-lg bg-accent px-3 py-1.5 text-2xs font-medium text-white hover:opacity-90"
        >
          <MessageSquarePlus size={13} /> Add note
        </button>
      </div>
      <div className="space-y-3">
        {notes.map((n) => (
          <div key={n.id} className="rounded-lg bg-surface-2 px-3 py-2">
            <div className="text-sm text-ink">{n.body}</div>
            <div className="mt-1 text-2xs text-ink-3">
              {n.author} · {formatDistanceToNow(new Date(n.created_at), { addSuffix: true })}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
