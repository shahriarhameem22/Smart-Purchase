"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Bell, ChevronDown, CircleUserRound, Menu, ShoppingCart, X } from "lucide-react";
import { useApp, useData } from "@/lib/app";
import { api } from "@/lib/api";
import { CURRENCIES, SYMBOLS, ago } from "@/lib/format";

const MAIN = [["Home", "/"], ["Compare", "/compare"], ["Price Alerts", "/alerts"], ["Saved", "/saved"]];
const MORE = [["Dashboard", "/account"], ["Currency Converter", "/currency"], ["More Stores", "/stores"], ["SmartBot", "/chat"], ["Help", "/help"], ["About Us", "/about"]];

export const Logo = () => <Link href="/" className="flex items-center gap-2.5 text-xl font-bold"><span className="grid h-9 w-9 place-items-center rounded-xl bg-[#0a66f5] text-white"><ShoppingCart size={20} strokeWidth={2.4} /></span>SmartPurchase</Link>;

function Drop({ label, button, children, className = "" }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null), path = usePathname();
  useEffect(() => setOpen(false), [path]);
  useEffect(() => {
    if (!open) return;
    const away = (e) => { if (e.key === "Escape" || (e.type === "pointerdown" && !ref.current?.contains(e.target))) setOpen(false); };
    document.addEventListener("pointerdown", away); document.addEventListener("keydown", away);
    return () => { document.removeEventListener("pointerdown", away); document.removeEventListener("keydown", away); };
  }, [open]);
  return <div ref={ref} className="relative"><button aria-expanded={open} aria-label={label} onClick={() => setOpen(!open)} className="flex items-center gap-1 rounded-lg p-2 hover:bg-soft">{button}</button>
    {open && <div className={`absolute right-0 top-full z-50 mt-2 rounded-xl border bg-card p-2 shadow-xl ${className}`}>{children}</div>}</div>;
}

function Notifications() {
  const { reloadMine } = useApp();
  const { data } = useData("/notifications", { mine: true, refreshInterval: 120000 });
  const button = <span className="relative"><Bell size={21} />{data?.unread > 0 && <span className="absolute -right-1.5 -top-1.5 grid h-[18px] min-w-[18px] place-items-center rounded-full bg-[#d11a4c] px-1 text-[11px] font-bold text-white">{data.unread}</span>}</span>;
  return (
    <Drop label={`Notifications, ${data?.unread || 0} unread`} button={button} className="w-[min(340px,calc(100vw-40px))] max-sm:-right-12">
      <div className="flex items-center justify-between px-2 py-1"><b>Notifications</b>{data?.unread > 0 && <button className="link text-sm" onClick={() => api("/notifications/read", { method: "POST" }).then(reloadMine).catch(() => {})}>Mark all read</button>}</div>
      <div className="max-h-96 overflow-y-auto">{!data?.items.length ? <p className="px-2 py-6 text-center text-muted">Nothing yet. Create a price alert and we'll tell you here when a price drops.</p>
        : data.items.map((n) => <Link key={n.id} href={n.listing_id ? `/product/${n.listing_id}` : "/alerts"} className={`block rounded-lg p-2.5 hover:bg-soft ${n.read ? "" : "bg-soft"}`}><b className="text-sm">{n.title}</b><p className="text-sm">{n.body}</p><span className="text-xs text-muted">{ago(n.at)}</span></Link>)}</div>
    </Drop>
  );
}

export function Header() {
  const { user, ready, logout, currency, setPref, t, say } = useApp();
  const path = usePathname(), router = useRouter();
  const [menu, setMenu] = useState(false);
  useEffect(() => setMenu(false), [path]);
  const on = (href) => (href === "/" ? path === "/" : path.startsWith(href));
  const item = "block rounded-lg px-3 py-2 hover:bg-soft";
  const leave = () => { logout(); say("You are logged out."); router.push("/"); };
  return (
    <header className="sticky top-0 z-30 border-b bg-card">
      <div className="wrap flex h-[68px] items-center gap-3 lg:gap-8">
        <Logo />
        <nav aria-label="Main" className="hidden h-full flex-1 items-center gap-7 lg:flex">
          {MAIN.map(([name, href]) => <Link key={href} href={href} aria-current={on(href) ? "page" : undefined} className={`flex h-full items-center border-b-2 pt-0.5 font-medium hover:text-brand ${on(href) ? "!border-[#0a66f5] text-brand" : "!border-transparent"}`}>{t(name)}</Link>)}
          <Drop label="More pages" button={<span className="flex items-center gap-1 font-medium">{t("More")}<ChevronDown size={16} /></span>} className="!left-0 w-52">{MORE.map(([name, href]) => <Link key={href} href={href} className={item}>{t(name)}</Link>)}</Drop>
        </nav>
        <div className="ml-auto flex items-center gap-1">
          <select aria-label="Currency" value={currency} onChange={(e) => setPref("currency", e.target.value)} className="rounded-lg border bg-card px-2 py-1.5 text-sm font-medium">{CURRENCIES.map((c) => <option key={c} value={c}>{c} {SYMBOLS[c].trim() !== c && `(${SYMBOLS[c].trim()})`}</option>)}</select>
          {user && <Notifications />}
          {user ? <Drop label="Your account" button={<CircleUserRound size={23} />} className="w-56">
            <div className="border-b px-3 pb-2"><b className="block truncate">{user.name}</b><span className="block truncate text-sm text-muted">{user.email}</span></div>
            {[["Dashboard", "/account"], ["Saved Items", "/saved"], ["Price Alerts", "/alerts"], ["Settings", "/account?tab=settings"]].map(([name, href]) => <Link key={href} href={href} className={item}>{t(name)}</Link>)}
            <button onClick={leave} className={`${item} w-full border-t text-left text-bad`}>{t("Log out")}</button></Drop>
            : ready && <Link href="/login" className="btn btn-main btn-sm ml-1 hidden sm:inline-flex">{t("Log in")}</Link>}
          <button className="rounded-lg p-2 hover:bg-soft lg:hidden" aria-label="Menu" aria-expanded={menu} onClick={() => setMenu(!menu)}>{menu ? <X /> : <Menu />}</button>
        </div>
      </div>
      {menu && <nav aria-label="Mobile" className="wrap grid max-h-[75dvh] gap-1 overflow-y-auto border-t py-3 lg:hidden">{[...MAIN, ...MORE].map(([name, href]) => <Link key={href} href={href} className={`${item} ${on(href) ? "bg-soft text-brand" : ""}`}>{t(name)}</Link>)}{!user && <Link href="/login" className="btn btn-main mt-2">{t("Log in")}</Link>}</nav>}
    </header>
  );
}

export function Footer() {
  return (
    <footer className="mt-16 border-t bg-card">
      <div className="wrap grid gap-6 py-8 pb-24 sm:grid-cols-[1fr_auto] sm:items-center sm:pb-8 sm:pr-48">
        <div><Logo /><p className="mt-2 text-sm text-muted">Better Prices. Smarter Choices. SmartPurchase does not sell products. You buy from the store itself.</p></div>
        <nav aria-label="Footer" className="flex flex-wrap gap-x-6 gap-y-2 font-medium">{[["About", "/about"], ["Privacy", "/privacy"], ["Terms", "/terms"], ["Contact", "/contact"]].map(([n, h]) => <Link key={h} href={h} className="hover:text-brand">{n}</Link>)}<span className="text-muted">© 2026 SmartPurchase</span></nav>
      </div>
    </footer>
  );
}
