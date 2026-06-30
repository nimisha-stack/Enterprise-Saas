"use client";
import { useState } from "react";
import { Search, Bell, ChevronDown } from "lucide-react";

export function Topbar({ notifications = 0 }: { notifications?: number }) {
  const [q, setQ] = useState("");
  return (
    <header className="sticky top-0 z-10 flex h-14 items-center gap-3 border-b border-line bg-bg/80 px-5 backdrop-blur">
      <div className="relative flex-1 max-w-md">
        <Search size={15} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-3" />
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search candidates, roles, or ask Copilot…"
          className="focusable h-9 w-full rounded-lg border border-line bg-surface pl-9 pr-12 text-sm placeholder:text-ink-3"
        />
        <kbd className="num absolute right-2.5 top-1/2 -translate-y-1/2 rounded border border-line bg-surface-2 px-1.5 py-0.5 text-2xs text-ink-3">
          /
        </kbd>
      </div>
      <button className="focusable relative grid h-9 w-9 place-items-center rounded-lg border border-line bg-surface text-ink-2 hover:text-ink">
        <Bell size={16} />
        {notifications > 0 && (
          <span className="num absolute -right-1 -top-1 grid h-4 min-w-4 place-items-center rounded-full bg-accent px-1 text-[10px] font-semibold text-white">
            {notifications}
          </span>
        )}
      </button>
      <button className="focusable flex items-center gap-2 rounded-lg border border-line bg-surface py-1 pl-1 pr-2 text-sm">
        <span className="grid h-7 w-7 place-items-center rounded-md bg-accent-weak text-2xs font-semibold text-accent">PR</span>
        <ChevronDown size={14} className="text-ink-3" />
      </button>
    </header>
  );
}
