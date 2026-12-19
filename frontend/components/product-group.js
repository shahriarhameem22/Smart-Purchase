"use client";
import Link from "next/link";
import { Bell, ExternalLink, Heart, Trophy } from "lucide-react";
import { useApp } from "@/lib/app";
import { ago, delivery, money, stock } from "@/lib/format";
import { Photo, StoreMark } from "./ui";

/** Put offers of the same product together. Each store keeps its best offer; available and cheapest come first. */
export function groupOffers(offers) {
  const order = (a, b) => (a.in_stock !== true) - (b.in_stock !== true) || (a.cost?.total ?? 1e12) - (b.cost?.total ?? 1e12);
  const groups = new Map();
  for (const o of offers) { const key = o.group ?? o.id; groups.set(key, [...(groups.get(key) || []), o]); }
  return [...groups.entries()].map(([key, list]) => {
    const perStore = new Map();
    for (const o of [...list].sort(order)) if (!perStore.has(o.store.id)) perStore.set(o.store.id, o);
    const prices = [...perStore.values()], best = prices[0], available = prices.filter((o) => o.in_stock === true && o.cost);
    const highest = available.length > 1 ? available[available.length - 1] : null;
    return { key, prices, best, name: best.name, image: (prices.find((o) => o.image) || best).image, score: Math.max(...list.map((o) => o.score ?? -999)),
      variant: Math.min(...list.map((o) => o.variant || 0)), compared: available.length, saving: highest ? highest.cost.total - best.cost.total : 0 };
  });
}

export function ProductGroup({ g, saved, onSave, picked, onPick }) {
  const { currency, setAlertFor, needUser } = useApp();
  const { best } = g, real = g.compared > 1;
  return (
    <article className={`card p-5 ${real ? "!border-[#12996a]" : ""}`}>
      <div className="flex flex-wrap gap-5">
        <Photo src={g.image} alt={g.name} className="h-32 w-32 flex-none" />
        <div className="min-w-52 flex-1">
          <Link href={`/product/${best.id}`} className="text-lg font-bold leading-snug hover:text-brand">{g.name}</Link>
          <p className="mt-1"><span className="num text-2xl font-bold">{money(best.cost?.total, currency)}</span> <span className="text-muted">at {best.store.name}</span></p>
          {real ? <p className="mt-2 flex flex-wrap items-center gap-2"><span className="tag bg-good-soft text-good"><Trophy size={14} />Lowest of {g.compared} stores</span>{g.saving > 0 && <span className="text-sm font-semibold text-good">{money(g.saving, currency)} less than the highest price</span>}</p>
            : <p className="mt-2 text-sm text-muted">{g.prices.length > 1 ? "Only one store has it in stock right now." : "We found this at one store only, so there is nothing to compare yet."}</p>}
        </div>
        <div className="flex items-start gap-1">
          <button onClick={() => needUser() && setAlertFor(best)} aria-label={`Price alert for ${g.name}`} className="rounded-lg p-2 text-brand hover:bg-soft"><Bell size={19} /></button>
          <button onClick={() => onSave(best)} aria-pressed={saved} aria-label={saved ? "Remove from saved" : "Save this product"} className="rounded-lg p-2 text-brand hover:bg-soft"><Heart size={19} className={saved ? "fill-current" : ""} /></button>
        </div>
      </div>
      <ul className="mt-4 divide-y divide-line border-t" aria-label={`Prices for ${g.name}`}>
        {g.prices.map((o, i) => (
          <li key={o.id} className="flex flex-wrap items-center gap-x-4 gap-y-1 py-3">
            <span className="flex min-w-40 flex-1 items-center gap-2.5"><StoreMark {...o.store} size={26} /><span><b className="font-semibold">{o.store.name}</b>{o.name !== g.name && <span className="line-clamp-1 text-xs text-muted">{o.name}</span>}</span></span>
            <span className="w-40 text-sm text-muted">{o.in_stock === true ? `${stock(o)}${o.delivery_max != null ? `, ${delivery(o)}` : ""}` : o.in_stock === false ? "Out of stock" : "Pre-order or not given"}<span className="block text-xs">Checked {ago(o.last_checked)}</span></span>
            <b className={`num w-28 text-right ${real && i === 0 ? "text-good" : ""}`}>{money(o.cost?.total, currency)}</b>
            <a href={o.url} target="_blank" rel="noopener noreferrer nofollow" aria-label={`Open ${o.name} at ${o.store.name}`} className={`btn btn-sm ${i === 0 ? "btn-main" : "btn-line"}`}>Visit<ExternalLink size={15} /></a>
          </li>))}
      </ul>
      <label className="mt-2 flex w-fit cursor-pointer items-center gap-2 text-sm"><input type="checkbox" checked={picked} onChange={() => onPick(best.id)} />Compare with other products</label>
    </article>
  );
}
