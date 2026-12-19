"use client";
import { use, useState } from "react";
import Link from "next/link";
import { Bell, Check, ExternalLink, Heart, ReceiptText, Share2, TriangleAlert } from "lucide-react";
import { useApp, useData, useSaved } from "@/lib/app";
import { api } from "@/lib/api";
import { SYMBOLS, ago, delivery, deliveryNote, discount, money, stock } from "@/lib/format";
import { Breakdown, StoreButton } from "@/components/product";
import { History } from "@/components/charts";
import { Loading, Modal, Photo, Problem, Rating, StoreMark, StoreName } from "@/components/ui";

const TABS = ["Overview", "Specifications", "Price history", "Shipping & returns"];

function BoughtIt({ o, close }) {
  const { say, reloadMine } = useApp();
  const [paid, setPaid] = useState(o.price);
  const submit = async (e) => { e.preventDefault(); try { await api("/orders", { method: "POST", body: { listing_id: o.id, paid: Number(paid) } }); say("Added to your order history."); reloadMine(); close(); } catch (err) { say(err.message, true); } };
  return <Modal title="Record a purchase" onClose={close}><form onSubmit={submit} className="grid gap-4"><p className="text-muted">Bought this at {o.store.name}? Note it here to keep your order history and see how much you saved.</p>
    <label className="grid gap-1.5 font-medium">What you paid ({(SYMBOLS[o.currency] || o.currency).trim()})<input className="field num" type="number" min="0.01" step="any" required value={paid} onChange={(e) => setPaid(e.target.value)} /></label><button className="btn btn-main">Save purchase</button></form></Modal>;
}

export default function Product({ params }) {
  const { id } = use(params);
  const { currency, location, setAlertFor, needUser, say } = useApp();
  const { data: o, error, waiting, mutate } = useData(/^\d+$/.test(id) ? `/listings/${id}` : "/listings/0", { priced: true });
  const { ids: saved, toggle } = useSaved();
  const [tab, setTab] = useState(TABS[0]), [photo, setPhoto] = useState(0), [bought, setBought] = useState(false);
  if (error) return <Problem error={error} retry={error.status === 404 ? null : mutate} />;
  if (waiting || !o) return <Loading rows={2} className="h-96" grid="lg:grid-cols-2" text="Reading the store's page for the latest price." />;
  const off = discount(o), isSaved = saved.has(o.id);
  const share = async () => { try { if (navigator.share) await navigator.share({ title: o.name, url: location_() }); else { await navigator.clipboard.writeText(location_()); say("Link copied."); } } catch (e) { if (e.name !== "AbortError") say("Copy the address from your browser to share this page.", true); } };
  const location_ = () => window.location.href;
  return (
    <>
      <title>{`${o.name} | SmartPurchase`}</title>
      {!o.live && <p className="mb-5 flex items-center gap-2 rounded-xl bg-warn-soft px-4 py-3 text-warn"><TriangleAlert size={19} className="flex-none" />{o.store.name} did not answer just now. This is the price from {ago(o.last_checked)}.</p>}
      <div className="grid grid-cols-[minmax(0,1fr)] gap-8 lg:grid-cols-[minmax(0,360px)_minmax(0,1fr)_250px]">
        <div><Photo src={o.images[photo]} alt={o.name} className="card h-80" size={90} />
          {o.images.length > 1 && <div className="mt-3 flex flex-wrap gap-2">{o.images.map((src, i) => <button key={src} onClick={() => setPhoto(i)} aria-label={`Photo ${i + 1}`} aria-pressed={photo === i} className={`rounded-xl border-2 ${photo === i ? "!border-[#0a66f5]" : ""}`}><Photo src={src} alt="" className="h-14 w-14" size={22} /></button>)}</div>}</div>
        <div><h1 className="text-[26px] font-bold leading-tight">{o.name}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1"><Rating value={o.rating} reviews={o.reviews} />{o.brand && <span className="text-sm text-muted">Brand: {o.brand}</span>}</div>
          <div className="mt-5 flex flex-wrap items-baseline gap-3"><span className="num text-3xl font-bold">{money(o.cost?.price ?? o.price, o.cost ? currency : o.currency)}</span>{off > 0 && <><s className="num text-muted">{money(o.cost.old_price, currency)}</s><span className="tag bg-warn-soft text-warn">{off}% off</span></>}
            <span className={`tag ${o.in_stock === false ? "bg-bad-soft text-bad" : o.in_stock ? "bg-good-soft text-good" : "bg-soft"}`}>{o.in_stock && <Check size={14} />}{o.in_stock == null ? "Stock not given" : stock(o)}</span></div>
          {o.currency !== currency && <p className="num mt-1 text-sm text-muted">The store's own price is {money(o.price, o.currency)}.</p>}
          <div className="mt-4 flex flex-wrap items-center gap-3"><StoreName store={o.store} />{o.condition !== "New" && <span className="tag bg-soft">{o.condition}</span>}<span className="text-sm text-muted">Price checked {ago(o.last_checked)}</span></div>
          <p className="mt-4">Delivery: <b className="font-semibold">{delivery(o)}</b> <span className="text-muted">{deliveryNote(o, location)}</span></p>
          {o.features.length > 0 && <div className="mt-4 flex flex-wrap gap-2">{o.features.map((f) => <span key={f} className="tag bg-soft">{f}</span>)}</div>}</div>
        <div className="grid content-start gap-2.5 sm:max-lg:grid-cols-2"><StoreButton o={o} />
          <button className="btn btn-line" onClick={() => needUser() && setAlertFor(o)}><Bell size={17} />Price alert</button>
          <button className="btn btn-line" aria-pressed={isSaved} onClick={() => toggle(o)}><Heart size={17} className={isSaved ? "fill-current" : ""} />{isSaved ? "Saved" : "Add to wishlist"}</button>
          <button className="btn btn-line" onClick={share}><Share2 size={17} />Share</button>
          <button className="btn btn-line" onClick={() => needUser() && setBought(true)}><ReceiptText size={17} />I bought this</button></div>
      </div>
      <div className="mt-10 grid grid-cols-[minmax(0,1fr)] items-start gap-6 lg:grid-cols-[minmax(0,1fr)_360px]">
        <section className="card min-w-0"><div role="tablist" className="flex gap-1 overflow-x-auto border-b px-3">{TABS.map((t) => <button key={t} role="tab" aria-selected={tab === t} onClick={() => setTab(t)} className={`flex-none border-b-2 px-3 py-3.5 font-medium ${tab === t ? "!border-[#0a66f5] text-brand" : "!border-transparent"}`}>{t}</button>)}</div>
          <div role="tabpanel" className="p-6">
            {tab === "Overview" && (o.highlights.length ? <ul className="grid list-disc gap-2 pl-5">{o.highlights.map((h) => <li key={h}>{h}</li>)}</ul> : <p className="text-muted">{o.store.name}: we only read its price list, so the full description is on the store page.</p>)}
            {tab === "Specifications" && (o.specs.length ? <dl className="grid">{o.specs.map(([k, v], i) => <div key={i} className="grid gap-x-4 border-b py-2.5 last:border-0 sm:grid-cols-[180px_1fr]"><dt className="text-muted">{k}</dt><dd>{v}</dd></div>)}</dl> : <p className="text-muted">{o.store.name}: we only read its price list, so the specifications are on the store page.</p>)}
            {tab === "Price history" && (o.history.length ? <><History points={o.history} currency={currency} /><p className="mt-4 text-sm text-muted">{o.history.length === 1 ? "No price change seen yet. We add a point each time the store changes the price." : `${o.history.length - 1} price change${o.history.length > 2 ? "s" : ""} since we started watching.`}{o.currency !== currency && ` Shown at today's exchange rate.`}</p></> : <p className="text-muted">Price history starts when exchange rates are available.</p>)}
            {tab === "Shipping & returns" && <div className="grid gap-3"><p>{o.store.name} handles delivery, warranty and returns. {deliveryNote(o, location)}</p>{o.store.note && <p>{o.store.note}</p>}<p>Please check the return policy on the store's website before you pay.</p><a className="link w-fit" href={o.url} target="_blank" rel="noopener noreferrer">Open the store page</a></div>}
          </div></section>
        <aside className="grid gap-6"><section className="card p-6"><h2 className="mb-4 text-lg font-bold">Total cost estimate</h2><Breakdown o={o} vertical /></section>
          <section className="card p-6"><h2 className="mb-3 text-lg font-bold">Other stores</h2>
            {o.others.length ? <ul className="mb-4 grid gap-3">{o.others.map((x) => <li key={x.id}><Link href={`/product/${x.id}`} className="flex items-center justify-between gap-3 rounded-lg hover:text-brand"><StoreName store={x.store} /><b className="num">{money(x.cost?.total, currency)}</b></Link></li>)}</ul> : <p className="mb-4 text-sm text-muted">We did not find the same product at another connected store.</p>}
            {o.search_links.length > 0 && <><p className="mb-2 text-sm text-muted">No live prices from these stores. Check them yourself:</p><ul className="grid gap-2">{o.search_links.map((s) => <li key={s.name}><a href={s.link} target="_blank" rel="noopener noreferrer" className="flex items-center gap-2 text-sm hover:text-brand"><StoreMark id={s.name.toLowerCase().split(" ")[0]} name={s.name} />Search on {s.name}<ExternalLink size={14} /></a></li>)}</ul></>}</section></aside>
      </div>
      {bought && <BoughtIt o={o} close={() => setBought(false)} />}
    </>
  );
}
