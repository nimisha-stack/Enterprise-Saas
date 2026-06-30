"use client";
import { useState } from "react";
import Link from "next/link";
import { Sparkles, ArrowUp } from "lucide-react";
import { askCopilot } from "@/lib/api";
import { Application } from "@/lib/types";
import { Topbar } from "@/components/shell/Topbar";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { DecisionBadge } from "@/components/ui/Badge";

const suggestions = [
  "Show candidates above 90%",
  "Who can join within 30 days?",
  "Who hasn't replied yet?",
  "Recommend the top five profiles",
];

interface Turn { q: string; understood?: string; results?: Application[]; loading?: boolean; }

export default function CopilotPage() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");

  async function ask(q: string) {
    if (!q.trim()) return;
    setInput("");
    const idx = turns.length;
    setTurns((t) => [...t, { q, loading: true }]);
    const res = await askCopilot("j1", q);
    setTurns((t) => t.map((turn, i) => i === idx ? { q, understood: res.understood, results: res.results } : turn));
  }

  return (
    <div>
      <Topbar />
      <div className="mx-auto flex h-[calc(100vh-3.5rem)] max-w-3xl flex-col px-5 py-6">
        <div className="mb-2 flex items-center gap-2">
          <div className="grid h-7 w-7 place-items-center rounded-lg bg-accent text-white"><Sparkles size={15} /></div>
          <h1 className="text-xl font-semibold tracking-tight">Recruiter Copilot</h1>
        </div>
        <p className="mb-4 text-sm text-ink-2">Ask about your candidates in plain English.</p>

        <div className="flex-1 space-y-5 overflow-y-auto pb-4">
          {turns.length === 0 && (
            <div className="flex flex-wrap gap-2 pt-2">
              {suggestions.map((s) => (
                <button key={s} onClick={() => ask(s)}
                  className="focusable rounded-full border border-line bg-surface px-3 py-1.5 text-2xs text-ink-2 hover:border-line-strong hover:text-ink">
                  {s}
                </button>
              ))}
            </div>
          )}
          {turns.map((t, i) => (
            <div key={i} className="space-y-2">
              <div className="flex justify-end">
                <div className="rounded-2xl rounded-br-sm bg-accent px-3.5 py-2 text-sm text-white">{t.q}</div>
              </div>
              <div className="rounded-2xl rounded-bl-sm bg-surface-2 px-3.5 py-3">
                {t.loading ? (
                  <div className="text-sm text-ink-3">Thinking…</div>
                ) : (
                  <>
                    <div className="mb-2 text-2xs text-ink-3">{t.understood}</div>
                    <div className="space-y-1">
                      {t.results?.map((r) => (
                        <Link key={r.id} href={`/candidates/${r.id}`}
                          className="focusable flex items-center gap-3 rounded-lg bg-surface px-2 py-1.5 hover:bg-bg">
                          <ScoreRing score={r.fit_score ?? 0} size={32} stroke={3.5} />
                          <span className="flex-1 truncate text-sm font-medium">{r.candidate_name}</span>
                          {r.ai_decision && <DecisionBadge decision={r.ai_decision} />}
                        </Link>
                      ))}
                    </div>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>

        <div className="relative">
          <input value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => e.key === "Enter" && ask(input)}
            placeholder="Ask Copilot…"
            className="focusable h-11 w-full rounded-xl border border-line bg-surface pl-4 pr-12 text-sm" />
          <button onClick={() => ask(input)} disabled={!input.trim()}
            className="focusable absolute right-2 top-1/2 grid h-7 w-7 -translate-y-1/2 place-items-center rounded-lg bg-accent text-white disabled:opacity-40">
            <ArrowUp size={15} />
          </button>
        </div>
      </div>
    </div>
  );
}
