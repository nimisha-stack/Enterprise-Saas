"use client";

export function Donut({ data }: { data: { label: string; value: number; color: string }[] }) {
  const total = data.reduce((s, d) => s + d.value, 0) || 1;
  const R = 52, stroke = 18, C = 2 * Math.PI * R;
  let offset = 0;
  return (
    <div className="flex items-center gap-5">
      <svg width="132" height="132" viewBox="0 0 132 132" className="-rotate-90">
        {data.map((d) => {
          const len = (d.value / total) * C;
          const seg = (
            <circle
              key={d.label} cx="66" cy="66" r={R} fill="none" stroke={d.color}
              strokeWidth={stroke} strokeDasharray={`${len} ${C - len}`} strokeDashoffset={-offset}
            />
          );
          offset += len;
          return seg;
        })}
      </svg>
      <div className="space-y-1.5">
        {data.map((d) => (
          <div key={d.label} className="flex items-center gap-2 text-sm">
            <span className="h-2.5 w-2.5 rounded-sm" style={{ background: d.color }} />
            <span className="text-ink-2">{d.label}</span>
            <span className="num ml-auto font-semibold">{Math.round((d.value / total) * 100)}%</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export function LineChart({ points }: { points: { x: string; y: number }[] }) {
  const w = 460, h = 150, pad = 24;
  const max = Math.max(...points.map((p) => p.y)) * 1.15;
  const step = (w - pad * 2) / (points.length - 1);
  const coords = points.map((p, i) => [pad + i * step, h - pad - (p.y / max) * (h - pad * 2)]);
  const path = coords.map((c, i) => `${i ? "L" : "M"}${c[0].toFixed(1)} ${c[1].toFixed(1)}`).join(" ");
  const area = `${path} L${coords.at(-1)![0].toFixed(1)} ${h - pad} L${pad} ${h - pad} Z`;
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="w-full">
      <path d={area} fill="var(--accent-weak)" />
      <path d={path} fill="none" stroke="var(--accent)" strokeWidth="2" strokeLinejoin="round" />
      {coords.map((c, i) => (
        <g key={i}>
          <circle cx={c[0]} cy={c[1]} r="3" fill="var(--accent)" />
          <text x={c[0]} y={h - 7} textAnchor="middle" className="num" fontSize="10" fill="var(--text-3)">
            {points[i].x}
          </text>
        </g>
      ))}
    </svg>
  );
}

export function GroupedBars({ data }: { data: { role: string; screened: number; shortlisted: number }[] }) {
  const max = Math.max(...data.map((d) => d.screened));
  return (
    <div className="space-y-3">
      {data.map((d) => (
        <div key={d.role}>
          <div className="mb-1 flex justify-between text-2xs text-ink-2">
            <span>{d.role}</span>
            <span className="num">{d.shortlisted}/{d.screened}</span>
          </div>
          <div className="relative h-2.5 rounded-full bg-surface-2">
            <div className="absolute h-2.5 rounded-full" style={{ width: `${(d.screened / max) * 100}%`, background: "var(--accent-weak)" }} />
            <div className="absolute h-2.5 rounded-full" style={{ width: `${(d.shortlisted / max) * 100}%`, background: "var(--accent)" }} />
          </div>
        </div>
      ))}
    </div>
  );
}
