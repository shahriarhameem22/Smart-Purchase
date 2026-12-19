"use client";
import { useMemo, useState } from "react";
import Link from "next/link";
import { Bell, BellRing, Pencil, Plus, RotateCcw, Search, Trash2 } from "lucide-react";
import { useApp, useData } from "@/lib/app";
import { api } from "@/lib/api";
import { ago, date, money } from "@/lib/format";
import { History } from "@/components/charts";
import { StoreButton } from "@/components/product";
import { Empty, Loading, LoginFirst, Modal, PageTitle, Photo, Problem, Rating, StoreName, Toggle } from "@/components/ui";

const TABS = [["All alerts", () => true], ["Price drops", (a) => a.status === "dropped"], ["Out of stock", (a) => a.status === "out_of_stock"], ["Expired", (a) => a.status === "expired"]];
const LABEL = { dropped: (a) => [`Price dropped by ${Math.abs(a.change)}%`, "bg-good-soft text-good"], increased: (a) => [`Price increased by ${a.change}%`, "bg-bad-soft text-bad"], watching: () => ["No change yet", "bg-soft text-muted"],
  out_of_stock: () => ["Out of stock", "bg-bad-soft text-bad"], expired: () => ["Expired", "bg-warn-soft text-warn"] };

function Picker({ close }) {
  const { setAlertFor, currency } = useApp();
  const [text, setText] = useState(""), [q, setQ] = useState("");
  const { data, error, waiting } = useData(q ? `/search?q=${encodeURIComponent(q)}` : null, { priced: true });
  return <Modal title="Which product?" onClose={close}>
    <form className="mb-4 flex gap-2" onSubmit={(e) => { e.preventDefault(); if (text.trim().length > 1) setQ(text.trim()); }}><input autoFocus className="field" aria-label="Product name" placeholder="e.g. redmi phone" value={text} onChange={(e) => setText(e.target.value)} /><button className="btn btn-main !px-3.5" aria-label="Search"><Search size={18} /></button></form>
    <div className="max-h-[50dvh] overflow-y-auto">{error ? <p className="text-bad">{error.message}</p> : waiting && q ? <Loading rows={3} className="h-16" text="Asking the stores." /> : data && !data.results.length ? <p className="text-muted">No live price found. Try the product type with the brand.</p>
      : data?.results.slice(0, 20).map((o) => <button key={o.id} onClick={() => { close(); setAlertFor(o); }} className="flex w-full items-center gap-3 rounded-xl p-2 text-left hover:bg-soft"><Photo src={o.image} alt="" className="h-14 w-14 flex-none" size={22} /><span className="min-w-0"><span className="line-clamp-2 text-sm font-semibold">{o.name}</span><span className="text-sm text-muted">{money(o.cost?.price, currency)} at {o.store.name}</span></span></button>)}</div></Modal>;
}

function AlertCard({ a, act }) {
  const { currency, setAlertFor } = useApp();
  const o = a.listing, [text, color] = LABEL[a.status](a);
  return (
    <article className="card grid gap-5 p-5 sm:grid-cols-[110px_minmax(0,1fr)] xl:grid-cols-[110px_minmax(0,1fr)_230px]">
      <Photo src={o.image} alt="" className="h-28 w-28" />
      <div className="min-w-0"><div className="mb-1 flex flex-wrap items-center gap-2"><span className={`tag ${color}`}>{text}</span>{a.reached && a.status !== "expired" && <span className="tag bg-good-soft text-good">Target reached</span>}</div>
        <Link href={`/product/${o.id}`} className="font-semibold hover:text-brand">{o.name}</Link>
        <p className="num mt-1">Target: <b>{money(a.target, currency)}</b></p><p className="num">Now: <b>{money(o.cost?.price, currency)}</b>{a.change !== 0 && <s className="ml-2 text-muted">{money(a.start, currency)}</s>}</p>
        <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1"><StoreName store={o.store} />{o.rating && <Rating value={o.rating} reviews={o.reviews} />}</div>
        <p className="mt-1 text-sm text-muted">Checked {ago(o.last_checked)}. {a.notified_at ? `Notified ${ago(a.notified_at)}.` : ""} {a.status === "expired" ? `Ended ${date(a.expires_at)}.` : `Ends ${date(a.expires_at)}.`}</p></div>
      <div className="flex flex-col gap-3 sm:col-start-2 xl:col-start-3"><div className="flex items-center justify-end gap-1 max-xl:justify-start">
        <button aria-label="Change target price" className="rounded-lg p-2 text-muted hover:bg-soft" onClick={() => setAlertFor({ ...o, alert: a })}><Pencil size={17} /></button>
        <button aria-label="Delete alert" className="rounded-lg p-2 text-muted hover:bg-soft hover:text-bad" onClick={() => window.confirm(`Delete the alert for ${o.name}?`) && act(`/alerts/${a.id}`, "DELETE", null, "Alert deleted.")}><Trash2 size={17} /></button>
        <Toggle on={a.active} label={`Alert for ${o.name}`} onChange={(active) => act(`/alerts/${a.id}`, "PATCH", { active }, active ? "Alert is on." : "Alert is off.")} /></div>
        {a.status === "out_of_stock" ? <p className="rounded-xl bg-soft p-3 text-sm">We'll tell you when it is back in stock.</p> : a.status === "expired" ? <p className="rounded-xl bg-soft p-3 text-sm">This alert has ended. Renew it to keep watching.</p> : a.history.length > 1 && <History points={a.history} currency={a.currency} small />}
        {a.status === "expired" ? <button className="btn btn-main btn-sm" onClick={() => act(`/alerts/${a.id}`, "PATCH", { days: 90 }, "Alert renewed for 90 days.")}><RotateCcw size={16} />Renew alert</button> : <StoreButton o={o} className={`btn btn-sm ${a.reached ? "btn-main" : "btn-line"}`} />}</div>
    </article>
  );
}

export default function Alerts() {
  const { user, ready, say, reloadMine, t } = useApp();
  const { data, error, waiting, mutate } = useData("/alerts", { mine: true, priced: true });
  const [tab, setTab] = useState(0), [add, setAdd] = useState(false), [f, setF] = useState({ category: "", store: "", sort: "new" });
  const list = useMemo(() => (data || []).filter((a) => TABS[tab][1](a) && (!f.category || a.listing.category === f.category) && (!f.store || a.listing.store.name === f.store))
    .sort((a, b) => (f.sort === "drop" ? a.change - b.change : f.sort === "price" ? (a.listing.cost?.price || 0) - (b.listing.cost?.price || 0) : b.id - a.id)), [data, tab, f]);
  const act = async (path, method, body, done) => { try { await api(path, { method, body }); say(done); reloadMine(); } catch (e) { say(e.message, true); } };
  const options = (get) => [...new Set((data || []).map(get))];
  const head = <PageTitle title="Price Alerts" text="Get notified when your favorite products drop in price." />;
  if (ready && !user) return <>{head}<LoginFirst icon={BellRing} title="Log in to use price alerts" text="Choose a product and your target price. We check it for you and tell you when it drops." /></>;
  return (
    <>{head}
      <section className="card mb-8 flex flex-wrap items-center gap-5 p-6"><span className="grid h-16 w-16 flex-none place-items-center rounded-full bg-soft text-brand"><BellRing size={30} /></span><div className="min-w-52 flex-1"><h2 className="text-lg font-bold">{t("Create a Price Alert")}</h2><p className="text-muted">Track any product and get notified when its price drops.</p></div><button className="btn btn-main" onClick={() => setAdd(true)}><Plus size={18} />{t("Add Alert")}</button></section>
      {error ? <Problem error={error} retry={mutate} /> : waiting ? <Loading rows={3} className="h-40" /> : !data?.length ? <Empty icon={Bell} title="No alerts yet" text="Add your first alert, or open any product and choose “Price alert”." />
        : <><div className="mb-4 flex flex-wrap items-center gap-2">{TABS.map(([name, test], i) => <button key={name} aria-pressed={tab === i} onClick={() => setTab(i)} className={`chip ${tab === i ? "chip-on" : ""}`}>{name} ({data.filter(test).length})</button>)}</div>
          <div className="mb-5 flex flex-wrap gap-3 text-sm"><select aria-label="Category" className="field !w-auto" value={f.category} onChange={(e) => setF({ ...f, category: e.target.value })}><option value="">All categories</option>{options((a) => a.listing.category).map((c) => <option key={c}>{c}</option>)}</select>
            <select aria-label="Store" className="field !w-auto" value={f.store} onChange={(e) => setF({ ...f, store: e.target.value })}><option value="">All stores</option>{options((a) => a.listing.store.name).map((c) => <option key={c}>{c}</option>)}</select>
            <select aria-label="Sort" className="field !w-auto" value={f.sort} onChange={(e) => setF({ ...f, sort: e.target.value })}><option value="new">Latest first</option><option value="drop">Biggest drop first</option><option value="price">Lowest price first</option></select></div>
          <div className="grid gap-4">{list.length ? list.map((a) => <AlertCard key={a.id} a={a} act={act} />) : <p className="card p-8 text-center text-muted">No alert fits this choice.</p>}</div></>}
      {add && <Picker close={() => setAdd(false)} />}
    </>
  );
}
