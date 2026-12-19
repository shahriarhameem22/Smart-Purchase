"use client";
import { useState } from "react";
import { Check } from "lucide-react";
import { date, money } from "@/lib/format";

/** Total cost of each offer. One colour; the lowest total also gets a label and an icon. */
export function TotalBars({ offers, currency, selected, onSelect }) {
  const rows = offers.filter((o) => o.cost);
  const top = Math.max(...rows.map((o) => o.cost.total)), low = Math.min(...rows.map((o) => o.cost.total));
  return (
    <div className="grid gap-3">
      {rows.map((o) => {
        const best = o.cost.total === low;
        return (
          <button key={o.id} onClick={() => onSelect(o.id)} aria-pressed={selected === o.id} title={`${o.name}: ${money(o.cost.total, currency)} at ${o.store.name}`}
            className={`-mx-2 grid gap-x-4 gap-y-1 rounded-lg p-2 text-left hover:bg-soft sm:grid-cols-[minmax(0,15rem)_1fr] sm:items-center ${selected === o.id ? "bg-soft" : ""}`}>
            <span className="truncate text-sm">{o.name} <span className="text-muted">({o.store.name})</span></span>
            <span className="flex items-center gap-3">
              <span className="block flex-1"><span className="block h-4 rounded-r" style={{ width: `${Math.max(2, (o.cost.total / top) * 100)}%`, background: best ? "var(--mark-good)" : "var(--mark)" }} /></span>
              <span className="num flex w-36 flex-none items-center gap-1.5 text-sm font-semibold">{money(o.cost.total, currency)}{best && <span className="inline-flex items-center gap-0.5 font-semibold text-good"><Check size={14} />Lowest</span>}</span>
            </span>
          </button>
        );
      })}
    </div>
  );
}

/** Price history as a step line: the price stays the same until the next change. */
export function History({ points, currency, small }) {
  const [at, setAt] = useState(null);
  if (!points?.length) return null;
  const now = Date.now(), data = [...points.map((p) => ({ t: +new Date(p.at), v: p.price })), { t: now, v: points[points.length - 1].price }];
  const W = small ? 220 : 640, H = small ? 56 : 200, left = small ? 2 : 8, right = small ? 6 : 12, up = small ? 6 : 26, down = small ? 6 : 26;
  const lo = Math.min(...data.map((d) => d.v)), hi = Math.max(...data.map((d) => d.v)), span = hi - lo || hi * 0.1 || 1;
  const t0 = data[0].t, time = now - t0 || 1;
  const x = (t) => left + ((t - t0) / time) * (W - left - right), y = (v) => hi === lo ? (up + H - down) / 2 : up + (1 - (v - lo) / span) * (H - up - down);
  const path = data.map((d, i) => (i ? `H${x(d.t)}V${y(d.v)}` : `M${x(d.t)} ${y(d.v)}`)).join("");
  const changes = data.length - 2;
  const label = `Price history: ${changes} change${changes === 1 ? "" : "s"} since ${date(points[0].at)}. Lowest ${money(lo, currency)}, highest ${money(hi, currency)}.`;
  const move = (e) => {
    const box = e.currentTarget.getBoundingClientRect(), t = t0 + (((e.clientX - box.left) / box.width) * W - left) / (W - left - right) * time;
    const i = data.findLastIndex((d) => d.t <= Math.max(t0, t));
    setAt({ t: Math.min(now, Math.max(t0, t)), v: data[Math.max(0, i)].v });
  };
  return (
    <div className="relative">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label} className="block w-full touch-pan-y" onPointerMove={move} onPointerLeave={() => setAt(null)}>
        {!small && [hi, lo].filter((v, i, a) => a.indexOf(v) === i).map((v) => <g key={v}><line x1={left} x2={W - right} y1={y(v)} y2={y(v)} stroke="var(--line)" /><text x={left} y={v === hi ? y(v) - 8 : y(v) + 18} fontSize="13" fill="var(--muted)">{money(v, currency)}</text></g>)}
        <path d={path} fill="none" stroke="var(--mark)" strokeWidth="2" strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
        <circle cx={x(now)} cy={y(data[data.length - 1].v)} r={small ? 3.5 : 4.5} fill="var(--mark)" stroke="var(--card)" strokeWidth="2" />
        {at && <g><line x1={x(at.t)} x2={x(at.t)} y1="0" y2={H} stroke="var(--muted)" strokeDasharray="3 3" /><circle cx={x(at.t)} cy={y(at.v)} r="4" fill="var(--mark)" stroke="var(--card)" strokeWidth="2" /></g>}
      </svg>
      {!small && <div className="flex justify-between text-xs text-muted"><span>{date(points[0].at)}</span><span>Today</span></div>}
      {at && <div className="pointer-events-none absolute -top-9 z-10 -translate-x-1/2 whitespace-nowrap rounded-lg border bg-card px-2.5 py-1 text-xs shadow-lg" style={{ left: `${Math.min(80, Math.max(20, (x(at.t) / W) * 100))}%` }}><b>{money(at.v, currency)}</b> <span className="text-muted">{date(at.t)}</span></div>}
    </div>
  );
}
