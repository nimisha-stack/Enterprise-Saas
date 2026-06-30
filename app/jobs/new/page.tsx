"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Sparkles, Wand2, ArrowLeft, Loader2 } from "lucide-react";
import Link from "next/link";
import { parseJD, createJob, startScreening } from "@/lib/api";
import { ParsedParams } from "@/lib/types";
import { Topbar } from "@/components/shell/Topbar";
import { EditableChips } from "@/components/ui/EditableChips";
import { SectionLabel } from "@/components/ui/Badge";

export default function NewJobPage() {
  const router = useRouter();
  const [title, setTitle] = useState("");
  const [company, setCompany] = useState("FieldAssist");
  const [jd, setJd] = useState("");
  const [params, setParams] = useState<ParsedParams | null>(null);
  const [parsing, setParsing] = useState(false);
  const [saving, setSaving] = useState(false);

  async function onParse() {
    if (!jd.trim()) return;
    setParsing(true);
    try { setParams(await parseJD(jd)); } finally { setParsing(false); }
  }

  async function onSaveAndScreen() {
    setSaving(true);
    try {
      const { id } = await createJob({ title, company_name: company, jd_text: jd });
      try { await startScreening(id); } catch {}
      router.push(`/jobs/${id}`);
    } finally { setSaving(false); }
  }

  return (
    <div>
      <Topbar />
      <div className="mx-auto max-w-3xl px-5 py-6">
        <Link href="/jobs" className="focusable mb-4 inline-flex items-center gap-1.5 text-sm text-ink-2 hover:text-ink">
          <ArrowLeft size={15} /> Jobs
        </Link>
        <h1 className="mb-1 text-xl font-semibold tracking-tight">New hiring requirement</h1>
        <p className="mb-5 text-sm text-ink-2">Paste the JD and let AI extract the screening criteria. You stay in control of every field.</p>

        <div className="card space-y-4 p-5">
          <div className="grid grid-cols-2 gap-3">
            <Field label="Role title">
              <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Senior Backend Engineer"
                className="focusable h-9 w-full rounded-lg border border-line bg-surface px-3 text-sm" />
            </Field>
            <Field label="Company">
              <input value={company} onChange={(e) => setCompany(e.target.value)}
                className="focusable h-9 w-full rounded-lg border border-line bg-surface px-3 text-sm" />
            </Field>
          </div>
          <Field label="Job description">
            <textarea value={jd} onChange={(e) => setJd(e.target.value)} rows={6} placeholder="Paste the full job description…"
              className="focusable w-full resize-none rounded-lg border border-line bg-surface px-3 py-2 text-sm" />
          </Field>
          <button onClick={onParse} disabled={parsing || !jd.trim()}
            className="focusable inline-flex items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-2 text-sm font-medium hover:bg-surface-2 disabled:opacity-50">
            {parsing ? <Loader2 size={15} className="animate-spin" /> : <Wand2 size={15} className="text-accent" />}
            {parsing ? "Reading the JD…" : "Parse with AI"}
          </button>
        </div>

        {params && (
          <div className="card mt-4 space-y-4 p-5">
            <div className="flex items-center gap-2 text-accent">
              <Sparkles size={15} /><span className="eyebrow text-accent">Extracted criteria — edit anything</span>
            </div>
            <Field label="Mandatory skills (a missing one means automatic reject)">
              <EditableChips value={params.mandatory_skills} tone="accent"
                onChange={(v) => setParams({ ...params, mandatory_skills: v })} placeholder="Add a skill…" />
            </Field>
            <Field label="Preferred skills">
              <EditableChips value={params.preferred_skills}
                onChange={(v) => setParams({ ...params, preferred_skills: v })} placeholder="Add a skill…" />
            </Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Min experience (years)">
                <input type="number" value={params.min_experience ?? ""} onChange={(e) => setParams({ ...params, min_experience: e.target.value ? +e.target.value : null })}
                  className="focusable h-9 w-full rounded-lg border border-line bg-surface px-3 text-sm num" />
              </Field>
              <Field label="Max notice (days)">
                <input type="number" value={params.max_notice_days ?? ""} onChange={(e) => setParams({ ...params, max_notice_days: e.target.value ? +e.target.value : null })}
                  className="focusable h-9 w-full rounded-lg border border-line bg-surface px-3 text-sm num" />
              </Field>
            </div>
            <Field label="Education requirement">
              <input value={params.education_req ?? ""} onChange={(e) => setParams({ ...params, education_req: e.target.value })}
                className="focusable h-9 w-full rounded-lg border border-line bg-surface px-3 text-sm" />
            </Field>
            <Field label="Locations">
              <EditableChips value={params.locations} onChange={(v) => setParams({ ...params, locations: v })} placeholder="Add a location…" />
            </Field>

            <button onClick={onSaveAndScreen} disabled={saving || !title}
              className="focusable inline-flex items-center gap-1.5 rounded-lg bg-accent px-4 py-2 text-sm font-medium text-white hover:opacity-90 disabled:opacity-50">
              {saving ? <Loader2 size={15} className="animate-spin" /> : <Sparkles size={15} />}
              {saving ? "Starting screening…" : "Save and screen candidates"}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <SectionLabel>{label}</SectionLabel>
      <div className="-mt-1">{children}</div>
    </div>
  );
}
