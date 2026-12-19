"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Heart, Scale, Trash2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { useApp, useData } from "@/lib/app";
import { api } from "@/lib/api";
import { date, money } from "@/lib/format";
import { Empty, Loading, LoginFirst, PageTitle, Photo, Problem, Rating, StoreName } from "@/components/ui";

const SORT = { recent: (a, b) => b.id - a.id, low: (a, b) => (a.listing.cost?.total || 0) - (b.listing.cost?.total || 0), high: (a, b) => (b.listing.cost?.total || 0) - (a.listing.cost?.total || 0) };

export default function Saved() {
  const { user, ready, say, reloadMine, currency } = useApp();
  const router = useRouter();
  const saved = useData("/saved", { mine: true, priced: true }), lists = useData("/comparisons", { mine: true, priced: true });
  const [tab, setTab] = useState("products"), [sort, setSort] = useState("recent"), [picked, setPicked] = useState([]);
  useEffect(() => { if (window.location.search.includes("tab=lists")) setTab("lists"); }, []);
  const head = <PageTitle title="Saved Items" text="Keep track of products you're interested in." />;
  if (ready && !user) return <>{head}<LoginFirst icon={Heart} title="Log in to see your saved items" text="Save products and comparisons, and find them again on any device." /></>;
  const remove = async (paths) => { try { await Promise.all(paths.map((p) => api(p, { method: "DELETE" }))); say("Removed."); setPicked([]); reloadMine(); } catch (e) { say(e.message, true); } };
  const items = saved.data || [], all = items.length > 0 && picked.length === items.length;
  const now = tab === "products" ? saved : lists;
  return (
    <>{head}
      <div role="tablist" className="mb-6 flex gap-6 border-b">{[["products", `Products (${items.length})`], ["lists", `Comparison lists (${lists.data?.length || 0})`]].map(([k, name]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className={`border-b-2 pb-3 font-medium ${tab === k ? "!border-[#0a66f5] text-brand" : "!border-transparent text-muted"}`}>{name}</button>)}</div>
      {now.error ? <Problem error={now.error} retry={now.mutate} /> : now.waiting ? <Loading rows={3} className="h-28" /> : tab === "products" ? (!items.length ? <Empty icon={Heart} title="Nothing saved yet" text="Press the heart on any product to keep it here."><Link href="/compare" className="btn btn-main">Find products</Link></Empty>
        : <div className="card"><div className="flex flex-wrap items-center gap-4 border-b p-4"><label className="flex items-center gap-3 font-medium"><input type="checkbox" checked={all} onChange={() => setPicked(all ? [] : items.map((s) => s.listing.id))} />Select all</label>
          {picked.length > 0 && <><button className="btn btn-line btn-sm" disabled={picked.length < 2 || picked.length > 4} onClick={() => router.push(`/compare?ids=${picked.join(",")}`)}><Scale size={16} />{picked.length > 4 ? "Compare (4 at most)" : "Compare"}</button><button className="btn btn-line btn-sm !text-bad" onClick={() => remove(picked.map((i) => `/saved/${i}`))}><Trash2 size={16} />Remove {picked.length}</button></>}
          <label className="ml-auto flex items-center gap-2 text-sm">Sort by<select className="field !min-h-10 !w-auto text-sm" value={sort} onChange={(e) => setSort(e.target.value)}><option value="recent">Recently saved</option><option value="low">Lowest price</option><option value="high">Highest price</option></select></label></div>
          <ul className="divide-y divide-line">{[...items].sort(SORT[sort]).map(({ listing: o, dropped, id }) => <li key={id} className="flex flex-wrap items-center gap-4 p-4"><input type="checkbox" aria-label={`Select ${o.name}`} checked={picked.includes(o.id)} onChange={() => setPicked((p) => (p.includes(o.id) ? p.filter((x) => x !== o.id) : [...p, o.id]))} /><Photo src={o.image} alt="" className="h-20 w-20 flex-none" size={28} />
            <div className="min-w-44 flex-1"><Link href={`/product/${o.id}`} className="font-semibold hover:text-brand">{o.name}</Link><div className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1"><b className="num">{money(o.cost?.total, currency)}</b><StoreName store={o.store} />{o.rating && <Rating value={o.rating} reviews={o.reviews} />}{dropped && <span className="tag bg-good-soft text-good">Price drop</span>}{o.in_stock === false && <span className="tag bg-bad-soft text-bad">Out of stock</span>}</div></div>
            <Link href={`/product/${o.id}`} className="btn btn-line btn-sm">View details</Link><button aria-label={`Remove ${o.name}`} className="rounded-lg p-2 text-muted hover:bg-soft hover:text-bad" onClick={() => remove([`/saved/${o.id}`])}><Trash2 size={18} /></button></li>)}</ul></div>)
        : !lists.data?.length ? <Empty icon={Scale} title="No saved comparisons" text="Compare 2 to 4 products, then press “Save comparison”."><Link href="/compare" className="btn btn-main">Compare products</Link></Empty>
        : <div className="grid gap-4 md:grid-cols-2">{lists.data.map((c) => <article key={c.id} className="card flex flex-col p-5"><div className="mb-3 flex items-start justify-between gap-3"><div><h2 className="font-bold">{c.name}</h2><p className="text-sm text-muted">{date(c.at)}</p></div><button aria-label={`Delete ${c.name}`} className="rounded-lg p-2 text-muted hover:bg-soft hover:text-bad" onClick={() => remove([`/comparisons/${c.id}`])}><Trash2 size={18} /></button></div>
          <ul className="mb-4 grid gap-2 text-sm">{c.items.map((o) => <li key={o.id} className="flex justify-between gap-3"><span className="truncate">{o.name}</span><b className="num flex-none">{money(o.cost?.total, currency)}</b></li>)}</ul><Link href={`/compare?ids=${c.items.map((o) => o.id).join(",")}`} className="btn btn-line btn-sm mt-auto">Open comparison</Link></article>)}</div>}
    </>
  );
}
