"use client";
import { useState } from "react";
import { Check, X, RotateCcw, Sparkles } from "lucide-react";
import { CandidateDetail, Decision } from "@/lib/types";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { DecisionBadge } from "@/components/ui/Badge";
import { componentLabels, componentWeights, scoreColor, decisionMeta } from "@/lib/format";
import { overrideDecision } from "@/lib/api";

export function ScorePanel({ c }: { c: CandidateDetail }) {
  const [decision, setDecision] = useState<Decision>(c.effective_decision);
  const [saving, setSaving] = useState(false);
  const overridden = decision !== c.ai_decision;

  async function set(d: Decision) {
    setDecision(d);
    setSaving(true);
    try { await overrideDecision(c.application_id, d); } catch {} finally { setSaving(false); }
  }

  const rows = Object.entries(c.breakdown) as [keyof typeof componentLabels, number][];

  return (
    <div className="card p-5">
      <div className="flex items-center gap-2 text-accent">
        <Sparkles size={15} />
        <span className="eyebrow text-accent">AI recommendation</span>
      </div>

      <div className="mt-3 flex items-center gap-4">
        <ScoreRing score={c.fit_score} size={72} stroke={7} />
        <div className="min-w-0">
          <DecisionBadge decision={decision} overridden={overridden} />
          <p className="mt-2 text-sm text-ink-2">{c.recommendation}</p>
        </div>
      </div>

      {c.missing_mandatory.length > 0 && (
        <div className="mt-3 rounded-lg bg-reject-bg px-3 py-2 text-2xs text-reject">
          Missing mandatory: {c.missing_mandatory.join(", ")} — rejected regardless of score.
        </div>
      )}

      {/* Override — the recruiter is always in control */}
      <div className="mt-4">
        <div className="eyebrow mb-2">Recruiter decision {saving && <span className="text-ink-3">· saving…</span>}</div>
        <div className="grid grid-cols-3 gap-1.5">
          <OverrideBtn active={decision === "auto_shortlist"} onClick={() => set("auto_shortlist")} d="auto_shortlist" icon={Check} />
          <OverrideBtn active={decision === "recruiter_review"} onClick={() => set("recruiter_review")} d="recruiter_review" icon={RotateCcw} />
          <OverrideBtn active={decision === "reject"} onClick={() => set("reject")} d="reject" icon={X} />
        </div>
      </div>

      {/* Weighted breakdown — the signature, made legible */}
      <div className="mt-5">
        <div className="eyebrow mb-3">Weighted breakdown</div>
        <div className="space-y-2">
          {rows.map(([k, v]) => (
            <div key={k} className="flex items-center gap-3">
              <div className="w-32 shrink-0 text-2xs text-ink-2">
                {componentLabels[k]}
                <span className="num ml-1 text-ink-3">{componentWeights[k]}%</span>
              </div>
              <div className="h-2 flex-1 overflow-hidden rounded-full bg-surface-2">
                <div className="h-2 rounded-full" style={{ width: `${v}%`, background: scoreColor(v) }} />
              </div>
              <div className="num w-8 shrink-0 text-right text-2xs font-semibold">{Math.round(v)}</div>
            </div>
          ))}
        </div>
      </div>

      {(c.strengths.length > 0 || c.weaknesses.length > 0) && (
        <div className="mt-5 grid grid-cols-2 gap-4 text-2xs">
          <div>
            <div className="eyebrow mb-2 text-shortlist">Strengths</div>
            <ul className="space-y-1 text-ink-2">{c.strengths.map((s) => <li key={s}>+ {s}</li>)}</ul>
          </div>
          <div>
            <div className="eyebrow mb-2 text-reject">Watch-outs</div>
            <ul className="space-y-1 text-ink-2">
              {c.weaknesses.length ? c.weaknesses.map((s) => <li key={s}>− {s}</li>) : <li className="text-ink-3">None flagged</li>}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}

function OverrideBtn({ active, onClick, d, icon: Icon }: {
  active: boolean; onClick: () => void; d: Decision; icon: typeof Check;
}) {
  const m = decisionMeta[d];
  return (
    <button
      onClick={onClick}
      className="focusable flex items-center justify-center gap-1.5 rounded-lg border px-2 py-2 text-2xs font-medium transition-colors"
      style={active
        ? { borderColor: m.band, background: `color-mix(in srgb, ${m.band} 10%, white)`, color: m.band }
        : { borderColor: "var(--border)", color: "var(--text-2)" }}
    >
      <Icon size={13} /> {m.label}
    </button>
  );
}
