"use client";
import { useState } from "react";
import Link from "next/link";
import { Bell, ExternalLink, Heart, Minus, TrendingDown } from "lucide-react";
import { useApp } from "@/lib/app";
import { api } from "@/lib/api";
import { SYMBOLS, delivery, discount, money } from "@/lib/format";
import { Modal, Photo, Rating, StoreName } from "./ui";

export function DealCard({ o }) {
  const off = discount(o);
  return (
    <Link href={`/product/${o.id}`} className="card flex items-center gap-4 p-4 transition-shadow hover:shadow-lg hover:shadow-blue-900/5">
      <Photo src={o.image} alt="" className="h-20 w-20 flex-none" size={30} />
      <span className="min-w-0"><span className="line-clamp-2 text-sm leading-snug">{o.name}</span>
        <b className="num mt-1 block">{money(o.cost?.price, o.cost?.currency)}</b>
        {off > 0 && <span className="inline-flex items-center gap-1 text-sm font-semibold text-warn"><TrendingDown size={14} />{off}% off</span>}</span>
    </Link>
  );
}

export function OfferCard({ o, saved, onSave, picked, onPick }) {
  return (
    <article className={"card relative flex flex-col p-4"}>
      <button onClick={() => onSave(o)} aria-pressed={saved} aria-label={saved ? "Remove from saved" : "Save this product"} className="absolute right-3 top-3 z-10 rounded-full bg-card/90 p-2 text-brand hover:bg-soft"><Heart size={18} className={saved ? "fill-current" : ""} /></button>
      <Photo src={o.image} alt={o.name} className="mb-3 h-36" />
      <Link href={`/product/${o.id}`} className="line-clamp-3 min-h-[3.9em] text-[15px] font-semibold leading-snug hover:text-brand">{o.name}</Link>
      <div className="mt-3 flex flex-wrap gap-1.5"><StoreName store={o.store} />{o.condition !== "New" && <span className="tag bg-soft">{o.condition}</span>}</div>
      <div className="mt-3"><span className="num text-xl font-bold">{money(o.cost?.total, o.cost?.currency)}</span>
        {o.cost && <p className="text-[13px] text-muted">{o.cost.complete ? "Total with shipping" : "Delivery charge not included"}{o.cost.duty > 0 && `, ${money(o.cost.duty, o.cost.currency)} est. duty`}</p>}</div>
      <dl className="mb-4 mt-2 grid gap-0.5 text-sm"><div className="flex gap-1.5"><dt className="text-muted">Delivery:</dt><dd>{delivery(o)}</dd></div>
        {o.in_stock === false && <div className="font-semibold text-bad">Out of stock</div>}{o.rating && <Rating value={o.rating} reviews={o.reviews} />}</dl>
      <div className="mt-auto grid gap-2.5"><Link href={`/product/${o.id}`} className="btn btn-main btn-sm">View details</Link>
        <label className="flex cursor-pointer items-center justify-center gap-2 text-sm"><input type="checkbox" checked={picked} onChange={() => onPick(o.id)} />Compare</label></div>
    </article>
  );
}

/** price + shipping + duty = total. Says so when the store does not give a part. */
export function Breakdown({ o, vertical }) {
  const c = o.cost;
  if (!c) return <p className="text-muted">Exchange rates are not available right now, so we can't work out the total. The store's price is {o.price.toLocaleString()} {o.currency}.</p>;
  const parts = [["Product price", money(c.price, c.currency)], ["Shipping", c.shipping == null ? "Not given" : c.shipping ? money(c.shipping, c.currency) : "Free"],
    ["Import duty & tax (est.)", c.duty ? money(c.duty, c.currency) : "None"]];
  const note = [!c.complete && o.store.note, c.duty > 0 && `Duty is an estimate at ${c.duty_rate}%. The real rate depends on the product.`].filter(Boolean).join(" ");
  if (vertical) return (
    <div><dl className="grid gap-2.5">{parts.map(([k, v]) => <div key={k} className="flex justify-between gap-4"><dt className="text-muted">{k}</dt><dd className="num font-medium">{v}</dd></div>)}
      <div className="flex justify-between gap-4 border-t pt-3 text-lg font-bold"><dt>Total cost</dt><dd className="num">{money(c.total, c.currency)}</dd></div></dl>
      {note && <p className="mt-3 text-sm text-muted">{note}</p>}</div>);
  return (
    <div><div className="grid gap-3 sm:grid-cols-4">{parts.map(([k, v]) => <div key={k} className="rounded-xl bg-soft p-3"><div className="text-sm text-muted">{k}</div><div className="num font-bold">{v}</div></div>)}
      <div className="rounded-xl bg-good-soft p-3"><div className="text-sm text-good">Total</div><div className="num text-lg font-bold">{money(c.total, c.currency)}</div></div></div>
      {note && <p className="mt-3 text-sm text-muted">{note}</p>}</div>);
}

export function AlertDialog() {
  const { alertFor: o, setAlertFor, say, reloadMine, user } = useApp();
  return o ? <AlertForm key={o.id} o={o} close={() => setAlertFor(null)} say={say} reload={reloadMine} email={user?.email_alerts} /> : null;
}
function AlertForm({ o, close, say, reload, email }) {
  const [target, setTarget] = useState(o.alert?.target_price ?? Math.round(o.price * 0.95 * 100) / 100);
  const [days, setDays] = useState(90), [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault(); setBusy(true);
    try { await api("/alerts", { method: "POST", body: { listing_id: o.id, target_price: Number(target), days: Number(days) } }); say("Alert is on. We'll tell you when the price reaches your target."); reload(); close(); }
    catch (err) { say(err.message, true); setBusy(false); }
  };
  return (
    <Modal title="Create a price alert" onClose={close}>
      <form onSubmit={submit} className="grid gap-4">
        <div className="flex items-center gap-3 rounded-xl bg-soft p-3"><Photo src={o.image} alt="" className="h-14 w-14 flex-none" size={24} /><div className="min-w-0"><p className="line-clamp-2 text-sm font-semibold">{o.name}</p><p className="text-sm text-muted">Now {money(o.price, o.currency)} at {o.store.name}</p></div></div>
        <label className="grid gap-1.5 font-medium">Tell me when the price is at or below
          <span className="relative"><span className="absolute left-3 top-2.5 text-muted">{SYMBOLS[o.currency] || o.currency}</span><input className="field num !pl-14" type="number" min="0.01" step="any" required value={target} onChange={(e) => setTarget(e.target.value)} /></span></label>
        <div className="flex flex-wrap gap-2">{[5, 10, 15].map((p) => <button key={p} type="button" className="chip" onClick={() => setTarget(Math.round(o.price * (1 - p / 100) * 100) / 100)}><Minus size={13} />{p}%</button>)}</div>
        <label className="grid gap-1.5 font-medium">Keep watching for<select className="field" value={days} onChange={(e) => setDays(e.target.value)}><option value="30">30 days</option><option value="90">90 days</option><option value="180">6 months</option></select></label>
        <button className="btn btn-main" disabled={busy}><Bell size={18} />{busy ? "Creating..." : "Create alert"}</button>
      </form>
    </Modal>
  );
}

export const StoreButton = ({ o, className = "btn btn-main" }) => <a href={o.url} target="_blank" rel="noopener noreferrer nofollow" className={className}>Buy at {o.store.name}<ExternalLink size={16} /></a>;
