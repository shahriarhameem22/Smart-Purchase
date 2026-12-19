"use client";
import Link from "next/link";
import { ArrowRight, Banknote, BellRing, Gamepad2, Headphones, Laptop, ShoppingCart, Smartphone, Tag, Truck, Watch } from "lucide-react";
import { useApp, useData } from "@/lib/app";
import { SearchBox } from "@/components/search-box";
import { DealCard } from "@/components/product";
import { Loading, Problem } from "@/components/ui";

const POPULAR = ["laptop", "smartphone", "headphones", "gaming mouse", "smartwatch"];
const VALUES = [[Tag, "Compare Prices", "See options from every connected store", "/compare"], [Truck, "Total Cost", "Shipping, import duty and tax added up", "/currency"],
  [Banknote, "Currency Conversion", "View any price in your own currency", "/currency"], [BellRing, "Price Alerts", "Get notified when a price drops", "/alerts"]];

function Art() {
  const tiles = [[Smartphone, "left-2 top-6"], [Headphones, "left-28 top-0"], [Laptop, "right-16 top-3"], [Gamepad2, "left-0 top-36"], [Watch, "right-0 top-28"]];
  return <div aria-hidden className="relative mx-auto hidden h-60 w-80 lg:block">
    {tiles.map(([Icon, place], i) => <span key={i} className={`absolute grid h-14 w-14 place-items-center rounded-2xl border border-white/60 bg-card text-brand shadow-lg shadow-blue-900/10 dark:border-line ${place}`}><Icon size={26} /></span>)}
    <ShoppingCart size={150} strokeWidth={1.5} className="absolute bottom-0 left-20 fill-[#0a66f5]/15 text-[#0a66f5]" /></div>;
}

export default function Home() {
  const { t } = useApp();
  const { data, error, waiting, mutate } = useData("/trending?limit=8", { priced: true });
  return (
    <>
      <section className="grid items-center gap-6 rounded-3xl bg-[linear-gradient(110deg,var(--card),var(--sky))] p-6 sm:p-10 lg:grid-cols-[1.4fr_1fr]">
        <div><h1 className="text-4xl font-bold leading-[1.1] sm:text-[44px]">{t("Better Prices. Smarter Choices.")}</h1>
          <p className="mb-6 mt-3 max-w-lg text-lg text-muted">{t("Compare prices, check delivery and see the total cost, all in one place.")}</p>
          <SearchBox />
          <div className="mt-4 flex flex-wrap items-center gap-2"><span className="text-sm text-muted">{t("Popular searches:")}</span>{POPULAR.map((p) => <Link key={p} href={`/compare?q=${encodeURIComponent(p)}`} className="chip bg-card">{p}</Link>)}</div></div>
        <Art />
      </section>
      <section aria-label="What you can do" className="card mt-6 grid divide-line max-sm:divide-y sm:grid-cols-2 lg:grid-cols-4 lg:divide-x">
        {VALUES.map(([Icon, title, text, href]) => <Link key={title} href={href} className="group p-6"><Icon size={26} className="mb-3 text-brand" /><h2 className="font-bold group-hover:text-brand">{t(title)}</h2><p className="text-sm text-muted">{text}</p></Link>)}
      </section>
      <section className="mt-10">
        <div className="mb-4 flex items-center justify-between"><h2 className="text-xl font-bold">{t("Trending Deals")}</h2><Link href="/compare?deals=1" className="link inline-flex items-center gap-1 text-sm">{t("View all deals")}<ArrowRight size={15} /></Link></div>
        {error ? <Problem error={error} retry={mutate} /> : waiting ? <Loading rows={4} className="h-28" grid="sm:grid-cols-2 lg:grid-cols-4" />
          : data?.length ? <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{data.map((o) => <DealCard key={o.id} o={o} />)}</div>
          : <p className="card p-6 text-muted">Deals appear here after the first price update. Search for a product to load live prices now.</p>}
      </section>
    </>
  );
}
