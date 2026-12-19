"use client";
import { useState } from "react";
import { ArrowLeftRight, Calculator } from "lucide-react";
import { useApp, useData } from "@/lib/app";
import { CURRENCIES, date, money } from "@/lib/format";
import { Loading, PageTitle, Problem } from "@/components/ui";

const n = (v) => Math.max(0, Number(v) || 0);

export default function Currency() {
  const { user } = useApp();
  const { data, error, waiting, mutate } = useData("/rates");
  const [from, setFrom] = useState("USD"), [to, setTo] = useState("BDT"), [amount, setAmount] = useState("100");
  const [price, setPrice] = useState("100"), [shipping, setShipping] = useState("15"), [duty, setDuty] = useState(null);
  const head = <PageTitle title="Currency Conversion" text="View prices in your local currency and compare total costs." />;
  if (error || (data && !Object.keys(data.rates).length)) return <>{head}<Problem error={error || new Error("Exchange rates are not available right now. Please try again in a few minutes.")} retry={mutate} /></>;
  if (waiting || !data) return <>{head}<Loading rows={2} className="h-72" grid="lg:grid-cols-[1.5fr_1fr]" /></>;
  const rate = data.rates[to] / data.rates[from], rateText = rate.toLocaleString("en-US", { maximumSignificantDigits: 6 });
  const dutyRate = duty ?? user?.duty_rate ?? data.duty_rate, base = n(price) + n(shipping), tax = (base * n(dutyRate)) / 100, total = base + tax;
  const pick = (value, set, label) => <label className="grid gap-1.5 text-sm font-medium">{label}<select className="field" value={value} onChange={(e) => set(e.target.value)}>{CURRENCIES.filter((c) => data.rates[c]).map((c) => <option key={c}>{c}</option>)}</select></label>;
  const input = (label, value, set, extra) => <label className="grid gap-1.5 text-sm font-medium">{label}<input className="field num" type="number" min="0" step="any" inputMode="decimal" value={value} onChange={(e) => set(e.target.value)} {...extra} /></label>;
  return (
    <>{head}
      <div className="grid items-start gap-6 lg:grid-cols-[1.5fr_1fr]">
        <div className="grid gap-6"><section className="card p-6"><div className="grid items-end gap-4 sm:grid-cols-[1fr_1fr_auto_1fr]">{pick(from, setFrom, "Convert from")}{input("Amount", amount, setAmount)}<button className="btn btn-line !px-3" aria-label="Swap currencies" onClick={() => { setFrom(to); setTo(from); }}><ArrowLeftRight size={18} /></button>{pick(to, setTo, "Convert to")}</div>
          <div className="mt-6 rounded-2xl bg-soft p-6"><p className="num text-2xl font-bold sm:text-3xl" aria-live="polite">{n(amount).toLocaleString()} {from} = {(n(amount) * rate).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} {to}</p>
            <p className="num mt-3 text-sm text-muted">1 {from} = {rateText} {to}. Rates from <a className="link" href="https://www.exchangerate-api.com" target="_blank" rel="noopener noreferrer">Exchange Rate API</a>, {date(data.updated_at)}{!data.fresh && " (the newest we could get)"}. Banks and cards add their own fee.</p></div></section>
          <section className="rounded-2xl bg-good-soft p-6" aria-live="polite"><h2 className="font-semibold text-good">Total estimated cost</h2><div className="mt-2 flex flex-wrap items-baseline justify-between gap-3"><p className="num">{money(n(price), from)} + {money(n(shipping), from)} + {money(tax, from)} duty = <b>{money(total, from)}</b></p><p className="num text-2xl font-bold">{money(total * rate, to)}</p></div></section></div>
        <section className="card grid gap-4 p-6"><h2 className="flex items-center gap-2 text-lg font-bold"><Calculator size={20} className="text-brand" />Total cost calculator</h2>{input(`Product price (${from})`, price, setPrice)}{input(`Shipping (${from})`, shipping, setShipping)}{input("Import duty & tax, % of price + shipping (estimate)", dutyRate, setDuty, { max: 300 })}
          <p className="text-sm text-muted">The total updates as you type. Duty differs a lot between products. Bangladesh Customs decides the real rate.</p></section>
      </div>
    </>
  );
}
