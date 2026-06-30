import clsx from "clsx";
import { Decision } from "@/lib/types";
import { decisionMeta } from "@/lib/format";

export function DecisionBadge({ decision, overridden }: { decision: Decision; overridden?: boolean }) {
  const m = decisionMeta[decision];
  return (
    <span className={clsx("inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-2xs font-semibold", m.cls)}>
      <span className="h-1.5 w-1.5 rounded-full" style={{ background: m.band }} />
      {m.label}
      {overridden && <span className="font-normal opacity-70">· overridden</span>}
    </span>
  );
}

export function Pill({ children }: { children: React.ReactNode }) {
  return (
    <span className="inline-flex items-center rounded-md border border-line bg-surface-2 px-2 py-0.5 text-2xs font-medium text-ink-2">
      {children}
    </span>
  );
}

export function SectionLabel({ children }: { children: React.ReactNode }) {
  return <div className="eyebrow mb-3">{children}</div>;
}
