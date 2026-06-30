"use client";
import { useState } from "react";
import { X } from "lucide-react";

export function EditableChips({ value, onChange, placeholder, tone = "neutral" }: {
  value: string[]; onChange: (v: string[]) => void; placeholder?: string;
  tone?: "neutral" | "accent";
}) {
  const [draft, setDraft] = useState("");
  const base = tone === "accent"
    ? "bg-accent-weak text-accent"
    : "bg-surface-2 text-ink-2 border border-line";

  function add() {
    const v = draft.trim();
    if (v && !value.includes(v)) onChange([...value, v]);
    setDraft("");
  }
  return (
    <div className="flex flex-wrap items-center gap-1.5 rounded-lg border border-line bg-surface p-2">
      {value.map((s) => (
        <span key={s} className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-2xs font-medium ${base}`}>
          {s}
          <button onClick={() => onChange(value.filter((x) => x !== s))} className="focusable opacity-60 hover:opacity-100" aria-label={`Remove ${s}`}>
            <X size={11} />
          </button>
        </span>
      ))}
      <input
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
        onKeyDown={(e) => { if (e.key === "Enter" || e.key === ",") { e.preventDefault(); add(); } }}
        onBlur={add}
        placeholder={value.length ? "" : placeholder}
        className="min-w-24 flex-1 bg-transparent px-1 py-1 text-sm outline-none placeholder:text-ink-3"
      />
    </div>
  );
}
