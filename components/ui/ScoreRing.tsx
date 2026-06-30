import { scoreColor } from "@/lib/format";

export function ScoreRing({ score, size = 64, stroke = 6 }: {
  score: number; size?: number; stroke?: number;
}) {
  const r = (size - stroke) / 2;
  const circ = 2 * Math.PI * r;
  const pct = Math.max(0, Math.min(100, score)) / 100;
  const color = scoreColor(score);
  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--surface-2)" strokeWidth={stroke} />
        <circle
          cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth={stroke}
          strokeLinecap="round" strokeDasharray={circ} strokeDashoffset={circ * (1 - pct)}
        />
      </svg>
      <span
        className="num absolute font-semibold text-ink"
        style={{ fontSize: size * 0.3 }}
      >
        {Math.round(score)}
      </span>
    </div>
  );
}
