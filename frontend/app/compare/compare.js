"use client";
import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ChevronDown, ExternalLink, MapPin, Radio, Save, Scale, SlidersHorizontal, TriangleAlert } from "lucide-react";
import { useApp, useData, useSaved } from "@/lib/app";
import { api } from "@/lib/api";
import { CITIES, ago, delivery, deliveryNote, money, stock } from "@/lib/format";
import { SearchBox } from "@/components/search-box";
import { Breakdown, OfferCard, StoreButton } from "@/components/product";
import { TotalBars } from "@/components/charts";
import { ProductGroup, groupOffers } from "@/components/product-group";
import { Empty, Loading, PageTitle, Problem, StoreMark } from "@/components/ui";

const CATEGORIES = { All: null, Mobile: "smartphone", Laptop: "laptop", Headphones: "headphones", Gaming: "gaming", Other: "smartwatch" };
const SORTS = { best: "Best match", cheapest: "Cheapest", fastest: "Fastest delivery", rating: "Highest rating" };
const NONE = { low: null, high: null, brands: [], stores: [], storages: [], features: [], conditions: [], days: "", stockOnly: false };
const compareBy = {
  best: (a, b) => (b.score ?? -999) - (a.score ?? -999),
  cheapest: (a, b) => (a.in_stock === false) - (b.in_stock === false) || (a.cost?.total ?? 1e12) - (b.cost?.total ?? 1e12),
  fastest: (a, b) => (a.in_stock === false) - (b.in_stock === false) || (a.delivery_max ?? 999) - (b.delivery_max ?? 999) || (a.cost?.total ?? 1e12) - (b.cost?.total ?? 1e12),
  rating: (a, b) => (b.rating || 0) - (a.rating || 0) || (a.cost?.total ?? 1e12) - (b.cost?.total ?? 1e12),
};
const tally = (offers, get) => Object.entries(offers.flatMap(get).filter(Boolean).reduce((m, k) => ({ ...m, [k]: (m[k] || 0) + 1 }), {})).sort((a, b) => b[1] - a[1]);

function Group({ title, options, picked, onChange }) {
  const [all, setAll] = useState(false);
  if (!options.length) return null;
  return (
    <details open className="group border-t py-4"><summary className="flex list-none items-center justify-between font-semibold">{title}<ChevronDown size={17} className="transition-transform group-open:rotate-180" /></summary>
      <div className="mt-3 grid gap-2.5">{options.slice(0, all ? 40 : 6).map(([name, count]) => <label key={name} className="flex cursor-pointer items-center gap-2.5 text-sm"><input type="checkbox" checked={picked.includes(name)} onChange={() => onChange(picked.includes(name) ? picked.filter((p) => p !== name) : [...picked, name])} /><span className="flex-1">{name}</span><span className="text-muted">{count}</span></label>)}
        {options.length > 6 && <button className="link w-fit text-sm" onClick={() => setAll(!all)}>{all ? "Show fewer" : `Show ${options.length - 6} more`}</button>}</div></details>
  );
}

function Filters({ offers, value, set, currency }) {
  const totals = offers.map((o) => o.cost?.total).filter((t) => t != null);
  const min = Math.floor(Math.min(...totals, Infinity)), max = Math.ceil(Math.max(...totals, 0));
  const low = value.low ?? min, high = value.high ?? max, step = Math.max(1, Math.round((max - min) / 200));
  const change = (patch) => set({ ...value, ...patch });
  return (
    <div className="card px-5 pb-2 pt-4">
      <div className="flex items-center justify-between pb-4"><h2 className="font-bold">Filters</h2><button className="link text-sm" onClick={() => set(NONE)}>Clear all</button></div>
      {totals.length > 1 && max > min && <fieldset className="border-t py-4"><legend className="sr-only">Total cost range</legend><p aria-hidden className="mb-4 font-semibold">Total cost ({currency})</p>
        <div className="relative mb-4 h-5"><div className="absolute inset-x-0 top-2 h-1 rounded bg-soft" /><div className="absolute top-2 h-1 rounded bg-[#0a66f5]" style={{ left: `${((low - min) / (max - min)) * 100}%`, right: `${100 - ((high - min) / (max - min)) * 100}%` }} />
          <input aria-label="Lowest total" className="range" type="range" min={min} max={max} step={step} value={low} onChange={(e) => change({ low: Math.min(+e.target.value, high) })} />
          <input aria-label="Highest total" className="range" type="range" min={min} max={max} step={step} value={high} onChange={(e) => change({ high: +e.target.value + step > max ? null : Math.max(+e.target.value, low) })} /></div>
        <div className="num flex justify-between text-sm"><span>{money(low, currency)}</span><span>{money(high, currency)}</span></div></fieldset>}
      <label className="flex cursor-pointer items-center gap-2.5 border-t py-4 text-sm font-semibold"><input type="checkbox" checked={value.stockOnly} onChange={() => change({ stockOnly: !value.stockOnly })} />Hide out of stock</label>
      <Group title="Store" options={tally(offers, (o) => [o.store.name])} picked={value.stores} onChange={(stores) => change({ stores })} />
      <Group title="Brand" options={tally(offers, (o) => [o.brand])} picked={value.brands} onChange={(brands) => change({ brands })} />
      <Group title="Storage" options={tally(offers, (o) => [o.storage])} picked={value.storages} onChange={(storages) => change({ storages })} />
      <Group title="Features" options={tally(offers, (o) => o.features)} picked={value.features} onChange={(features) => change({ features })} />
      <Group title="Condition" options={tally(offers, (o) => [o.condition])} picked={value.conditions} onChange={(conditions) => change({ conditions })} />
      <label className="grid gap-2 border-t py-4 font-semibold">Delivery speed<select className="field !min-h-10 text-sm font-normal" value={value.days} onChange={(e) => change({ days: e.target.value })}><option value="">Any</option><option value="3">Within 3 days</option><option value="7">Within a week</option><option value="21">Within 3 weeks</option></select></label>
    </div>
  );
}

function passes(o, f) {
  const t = o.cost?.total;
  return (f.low == null || (t != null && t >= f.low)) && (f.high == null || (t != null && t <= f.high)) && (!f.brands.length || f.brands.includes(o.brand)) && (!f.stores.length || f.stores.includes(o.store.name))
    && (!f.storages.length || f.storages.includes(o.storage)) && f.features.every((x) => o.features.includes(x)) && (!f.conditions.length || f.conditions.includes(o.condition))
    && (!f.days || (o.delivery_max != null && o.delivery_max <= +f.days)) && (!f.stockOnly || o.in_stock !== false);
}

/** Which stores answered, and why the others did not */
function Sources({ stores }) {
  const live = stores.filter((s) => s.status === "live"), bad = stores.filter((s) => s.status === "error"), off = stores.filter((s) => s.status === "not_connected");
  return (
    <details className="card group mb-5 px-4 py-3"><summary className="flex list-none flex-wrap items-center gap-x-4 gap-y-1.5 text-sm">
      {live.length > 0 && <span className="inline-flex items-center gap-1.5 font-semibold text-good"><Radio size={16} />Live: {live.map((s) => `${s.name} (${s.count})`).join(", ")}</span>}
      {bad.length > 0 && <span className="inline-flex items-center gap-1.5 font-semibold text-bad"><TriangleAlert size={16} />Not answering: {bad.map((s) => s.name).join(", ")}</span>}
      {off.length > 0 && <span className="text-muted">No live prices: {off.map((s) => s.name).join(", ")}</span>}
      <span className="link ml-auto inline-flex items-center gap-1">Why?<ChevronDown size={15} className="transition-transform group-open:rotate-180" /></span></summary>
      <ul className="mt-3 grid gap-3 border-t pt-3">{stores.map((s) => <li key={s.id} className="flex flex-wrap items-start gap-3 text-sm"><StoreMark {...s} /><span className="min-w-48 flex-1"><b>{s.name}</b><span className="block text-muted">{s.status === "live" ? s.note || "Live prices." : s.message}</span></span><a className="link inline-flex items-center gap-1" href={s.link} target="_blank" rel="noopener noreferrer">Open in {s.name}<ExternalLink size={14} /></a></li>)}</ul></details>
  );
}

function Table({ offers, currency, selected, onSelect }) {
  const low = Math.min(...offers.map((o) => o.cost?.total ?? Infinity));
  const rows = [["Price", (o) => money(o.cost?.price, currency)], ["Shipping", (o) => (o.cost?.shipping == null ? "Not given" : o.cost.shipping ? money(o.cost.shipping, currency) : "Free")],
    ["Import duty & tax (est.)", (o) => (o.cost?.duty ? money(o.cost.duty, currency) : "None")], ["Total cost", (o) => <b className={o.cost?.total === low ? "text-good" : ""}>{money(o.cost?.total, currency)}</b>],
    ["Delivery time", delivery], ["Stock", stock], ["Rating", (o) => (o.rating ? `${o.rating} / 5` : "Not given")], ["Condition", (o) => o.condition], ["Price checked", (o) => ago(o.last_checked)]];
  return (
    <div className="card overflow-x-auto"><table className="w-full min-w-[640px] text-sm"><thead><tr className="align-top"><th className="w-40 p-4 text-left font-semibold">Side by side</th>
      {offers.map((o) => <th key={o.id} className={`p-4 text-left font-semibold ${selected === o.id ? "bg-soft" : ""}`}><button className="text-left hover:text-brand" aria-pressed={selected === o.id} onClick={() => onSelect(o.id)}><span className="line-clamp-2">{o.name}</span><span className="font-normal text-muted">{o.store.name}</span></button></th>)}</tr></thead>
      <tbody>{rows.map(([name, get]) => <tr key={name} className="border-t"><th scope="row" className="p-4 py-3 text-left font-medium text-muted">{name}</th>{offers.map((o) => <td key={o.id} className={`num p-4 py-3 ${selected === o.id ? "bg-soft" : ""}`}>{get(o)}</td>)}</tr>)}
        <tr className="border-t"><th className="p-4 text-left font-medium text-muted">Store page</th>{offers.map((o) => <td key={o.id} className={`p-4 ${selected === o.id ? "bg-soft" : ""}`}><StoreButton o={o} className="btn btn-line btn-sm" /></td>)}</tr></tbody></table></div>
  );
}

export default function Compare() {
  const params = useSearchParams(), router = useRouter();
  const { currency, location, setPref, say, needUser, reloadMine } = useApp();
  const q = params.get("q") || "", ids = params.get("ids"), deals = params.get("deals");
  const path = ids ? `/listings?ids=${ids}` : q.trim().length > 1 ? `/search?q=${encodeURIComponent(q)}` : deals ? "/trending?limit=40" : null;
  const { data, error, waiting, mutate } = useData(path, { priced: true });
  const { ids: saved, toggle } = useSaved();
  const [sort, setSort] = useState("best"), [category, setCategory] = useState("All"), [filters, setFilters] = useState(NONE);
  const [picks, setPicks] = useState([]), [chosen, setChosen] = useState(null), [shown, setShown] = useState(12), [open, setOpen] = useState(false);
  useEffect(() => { setFilters(NONE); setCategory("All"); setPicks([]); setChosen(null); setShown(12); if (/cheap/i.test(q)) setSort("cheapest"); else if (/fastest/i.test(q)) setSort("fastest"); else setSort("best"); }, [q, ids, deals]);
  useEffect(() => setFilters((f) => ({ ...f, low: null, high: null })), [currency]);

  const all = useMemo(() => (Array.isArray(data) ? data : data?.results) || [], [data]);
  const inCategory = useMemo(() => all.filter((o) => category === "All" || o.category === category), [all, category]);
  const offers = useMemo(() => { const kept = inCategory.filter((o) => passes(o, filters)); return deals && sort === "best" ? kept : [...kept].sort(compareBy[sort]); }, [inCategory, filters, sort, deals]);
  const byProduct = !ids && !deals;
  const groups = useMemo(() => {
    const list = groupOffers(offers);
    if (sort === "best") return list.sort((a, b) => a.variant - b.variant || (b.compared > 1) - (a.compared > 1) || b.score - a.score);
    return list.sort((a, b) => compareBy[sort](a.best, b.best));
  }, [offers, sort]);
  const compared = groups.filter((g) => g.compared > 1).length, first = groups.find((g) => g.prices.length > 1);
  const side = picks.length >= 2 ? picks.map((id) => all.find((o) => o.id === id)).filter(Boolean) : byProduct && first ? first.prices.slice(0, 5) : offers.slice(0, 4);
  const amount = byProduct ? groups.length : offers.length;
  const focus = side.find((o) => o.id === chosen) || side[0];
  const pick = (id) => setPicks((p) => { if (p.includes(id)) return p.filter((x) => x !== id); if (p.length === 4) { say("You can compare up to 4 products at a time.", true); return p; } return [...p, id]; });
  const save = async () => {
    if (!needUser()) return;
    try { await api("/comparisons", { method: "POST", body: { name: q || side.map((o) => o.name.split(" ").slice(0, 3).join(" ")).join(" vs ").slice(0, 120), listing_ids: side.slice(0, 4).map((o) => o.id) } }); say("Comparison saved."); reloadMine(); } catch (e) { say(e.message, true); }
  };
  const chooseCategory = (c) => { if (!path && CATEGORIES[c]) router.push(`/compare?q=${CATEGORIES[c]}`); else { setCategory(c); setFilters(NONE); } };

  return (
    <>
      <PageTitle title="Compare Products" text="Find the best deals side by side." />
      <SearchBox value={q}><label className="flex items-center gap-1.5 border-l pl-3 max-sm:border-0"><MapPin size={18} className="text-muted" /><select aria-label="Delivery city" value={location} onChange={(e) => setPref("location", e.target.value)} className="h-11 bg-card pr-1">{CITIES.map((c) => <option key={c}>{c}</option>)}</select></label></SearchBox>
      <div className="my-5 flex gap-2 overflow-x-auto pb-1">{Object.keys(CATEGORIES).map((c) => <button key={c} aria-pressed={category === c} onClick={() => chooseCategory(c)} className={`chip flex-none ${category === c ? "chip-on" : ""}`}>{c}</button>)}</div>

      {!path ? <Empty icon={Scale} title="What would you like to compare?" text="Type a product above, or pick a category. You can add a budget, like “earbuds under 5000”." />
        : error ? <Problem error={error} retry={mutate} />
        : waiting ? <Loading rows={4} className="h-96" grid="sm:grid-cols-2 lg:grid-cols-4" text="Asking the stores for live prices. This can take a few seconds." />
        : <>
          {data?.stores && <Sources stores={data.stores} />}
          {!all.length ? <Empty icon={Scale} title={ids ? "These products are no longer available" : `No live price found for “${q || "deals"}”`}
            text={data?.budget?.max || data?.budget?.min ? "Try a different budget or a simpler name." : "Try the product type with the brand, like “redmi phone” or “jbl earbuds”. You can also open the same search in a store from the list above."} />
            : <div className="grid grid-cols-[minmax(0,1fr)] items-start gap-6 lg:grid-cols-[250px_minmax(0,1fr)]">
              <aside><button className="btn btn-line mb-3 w-full lg:hidden" aria-expanded={open} onClick={() => setOpen(!open)}><SlidersHorizontal size={17} />{open ? "Hide filters" : "Filters"}</button>
                <div className={open ? "" : "hidden lg:block"}><Filters offers={inCategory} value={filters} set={setFilters} currency={currency} /></div></aside>
              <div className="grid min-w-0 grid-cols-[minmax(0,1fr)] gap-8">
                <section><div className="mb-6 flex flex-wrap items-center justify-between gap-3"><div><h2 className="text-lg font-bold">{deals ? "Biggest discounts right now" : ids ? "Your comparison" : "Products"} <span className="font-normal text-muted">({amount} found)</span></h2>{data?.updated_at && <p className="text-sm text-muted">{compared > 0 ? `${compared} sold by more than one store. ` : ""}Updated {ago(data.updated_at)}</p>}</div>
                  <label className="flex items-center gap-2 text-sm">Sort by<select className="field !min-h-10 !w-auto text-sm" value={sort} onChange={(e) => setSort(e.target.value)}>{Object.entries(SORTS).map(([k, v]) => <option key={k} value={k}>{deals && k === "best" ? "Biggest discount" : v}</option>)}</select></label></div>
                  {byProduct && groups.length ? <div className="grid gap-4">{groups.slice(0, shown).map((g) => <ProductGroup key={g.key} g={g} saved={saved.has(g.best.id)} onSave={toggle} picked={picks.includes(g.best.id)} onPick={pick} />)}</div>
                    : offers.length ? <div className="grid gap-x-4 gap-y-6 sm:grid-cols-2 xl:grid-cols-4">{offers.slice(0, shown).map((o) => <OfferCard key={o.id} o={o} saved={saved.has(o.id)} onSave={toggle} picked={picks.includes(o.id)} onPick={pick} />)}</div>
                    : <div className="card p-8 text-center"><p>No product matches these filters.</p><button className="link mt-2" onClick={() => { setFilters(NONE); setCategory("All"); }}>Clear filters</button></div>}
                  {amount > shown && <button className="btn btn-line mx-auto mt-6 flex" onClick={() => setShown(shown + 12)}>Show more</button>}</section>
                {side.length > 1 && <>
                  <section><div className="mb-3 flex flex-wrap items-center justify-between gap-3"><div><h2 className="text-lg font-bold">Comparison table</h2><p className="text-sm text-muted">{picks.length >= 2 ? "The products you ticked." : byProduct && first ? `${first.name} at every store that sells it. Tick “Compare” on 2 to 4 products to choose your own.` : "The top results. Tick “Compare” on 2 to 4 products to choose your own."}</p></div><button className="btn btn-line btn-sm" onClick={save}><Save size={16} />Save comparison</button></div>
                    <Table offers={side} currency={currency} selected={focus.id} onSelect={setChosen} /></section>
                  <section className="card p-5 sm:p-6"><h2 className="text-lg font-bold">Total cost breakdown</h2><p className="mb-4 text-sm text-muted">{focus.name} at {focus.store.name}. {deliveryNote(focus, location)}</p><Breakdown o={focus} /></section>
                  {side.filter((o) => o.cost).length > 1 && <section className="card p-5 sm:p-6"><h2 className="mb-4 text-lg font-bold">Total cost comparison</h2><TotalBars offers={side} currency={currency} selected={focus.id} onSelect={setChosen} /><p className="mt-4 text-sm text-muted">Shops may sell different versions of the same model. Check the storage, the region and whether the warranty is official before you buy.</p></section>}</>}
              </div></div>}
        </>}
    </>
  );
}
