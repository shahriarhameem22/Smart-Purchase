"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { BellRing, CircleHelp, CircleUserRound, Heart, Info, LayoutDashboard, MessageSquare, ReceiptText, Scale, Settings as Gear, Trash2, Wallet } from "lucide-react";
import { useApp, useData } from "@/lib/app";
import { api, store } from "@/lib/api";
import { CITIES, CURRENCIES, ago, date, money } from "@/lib/format";
import { Empty, Loading, LoginFirst, Modal, Problem, Toggle } from "@/components/ui";

const MENU = [["Dashboard", "/account", LayoutDashboard], ["Orders", "/account?tab=orders", ReceiptText], ["Saved items", "/saved", Heart], ["Price alerts", "/alerts", BellRing], ["Compare list", "/saved?tab=lists", Scale], ["Settings", "/account?tab=settings", Gear], ["Help & support", "/help", CircleHelp], ["About us", "/about", Info], ["Feedback", "/contact", MessageSquare]];
const ICONS = { saved: Heart, alert: BellRing, compare: Scale, order: ReceiptText };

function Overview({ user }) {
  const { data, error, waiting, mutate } = useData("/me/summary", { mine: true });
  if (error) return <Problem error={error} retry={mutate} />;
  if (waiting || !data) return <Loading rows={4} className="h-28" grid="sm:grid-cols-2 xl:grid-cols-4" />;
  const tiles = [[Heart, "Saved items", data.saved, "/saved"], [BellRing, "Active alerts", data.alerts, "/alerts"], [Scale, "Comparisons", data.comparisons, "/saved?tab=lists"], [Wallet, "Total saved", money(data.money_saved, data.currency), "/account?tab=orders"]];
  return (
    <><h1 className="text-[28px] font-bold">Welcome back, {user.name.split(" ")[0]}!</h1><p className="mb-6 text-muted">Here's what's happening with your SmartPurchase account.</p>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{tiles.map(([Icon, name, value, href]) => <Link key={name} href={href} className="card p-5 hover:shadow-lg hover:shadow-blue-900/5"><span className="flex items-center gap-2 text-sm text-muted"><Icon size={18} className="text-brand" />{name}</span><b className="mt-2 block text-2xl">{value}</b></Link>)}</div>
      <div className="mt-6 grid items-start gap-6 xl:grid-cols-[1fr_300px]"><section className="card p-6"><h2 className="mb-3 text-lg font-bold">Recent activity</h2>{data.activity.length ? <ul className="divide-y divide-line">{data.activity.map((a, i) => { const Icon = ICONS[a.kind] || Info; return <li key={i} className="flex items-center gap-3 py-3"><Icon size={18} className="flex-none text-brand" /><span className="min-w-0 flex-1 break-words">{a.text}</span><span className="flex-none text-sm text-muted">{ago(a.at)}</span></li>; })}</ul> : <p className="text-muted">Nothing yet. Save a product or create an alert to start.</p>}</section>
        <div className="grid gap-6"><section className="rounded-2xl bg-[#0a55d6] p-6 text-white"><BellRing size={28} /><h2 className="mt-3 text-xl font-bold">Get better deals with price alerts</h2><p className="mb-5 mt-1 text-blue-100">Never miss a price drop again.</p><Link href="/alerts" className="btn bg-white text-[#0752cc]">Set an alert</Link></section>
          <section className="card p-6"><h2 className="font-bold">Premium</h2><p className="mb-4 mt-1 text-sm text-muted">We are thinking about a paid plan with faster checks.</p><Link href="/premium" className="btn btn-line btn-sm">See the idea</Link></section></div></div></>
  );
}

function Orders() {
  const { say, reloadMine } = useApp();
  const { data, error, waiting, mutate } = useData("/orders", { mine: true });
  if (error) return <Problem error={error} retry={mutate} />;
  if (waiting || !data) return <Loading rows={3} className="h-20" />;
  const remove = async (id) => { if (!window.confirm("Remove this purchase from your history?")) return; try { await api(`/orders/${id}`, { method: "DELETE" }); reloadMine(); } catch (e) { say(e.message, true); } };
  return <><h1 className="text-[28px] font-bold">Order history</h1><p className="mb-6 text-muted">Purchases you recorded. Orders are placed and delivered by the stores, not by SmartPurchase.</p>
    {!data.length ? <Empty icon={ReceiptText} title="No purchases recorded" text="After buying something from a store, open the product here and press “I bought this”."><Link href="/compare" className="btn btn-main">Find products</Link></Empty>
      : <div className="card overflow-x-auto"><table className="w-full min-w-[620px]"><thead><tr className="text-left text-sm text-muted">{["Product", "Store", "Date", "Paid", "Saved", ""].map((h) => <th key={h} className="p-4 font-medium">{h}</th>)}</tr></thead><tbody>{data.map((o) => <tr key={o.id} className="border-t"><td className="p-4 font-medium">{o.listing_id ? <Link className="hover:text-brand" href={`/product/${o.listing_id}`}>{o.name}</Link> : o.name}</td><td className="p-4">{o.store}</td><td className="p-4">{date(o.at)}</td><td className="num p-4">{money(o.paid, o.currency)}</td><td className="num p-4">{o.regular_price > o.paid ? money(o.regular_price - o.paid, o.currency) : "None"}</td><td className="p-4"><button aria-label={`Remove ${o.name}`} className="rounded-lg p-2 text-muted hover:text-bad" onClick={() => remove(o.id)}><Trash2 size={17} /></button></td></tr>)}</tbody></table></div>}</>;
}

const Section = ({ title, text, children }) => <section className="card p-6"><h2 className="text-lg font-bold">{title}</h2>{text && <p className="mt-1 text-sm text-muted">{text}</p>}<div className="mt-4 grid gap-4">{children}</div></section>;
const Field = ({ label, children }) => <label className="grid gap-1.5 font-medium">{label}{children}</label>;

function Settings({ user }) {
  const { setUser, say, setPref, logout } = useApp();
  const router = useRouter();
  const { data: status } = useData("/status");
  const [me, setMe] = useState({ name: user.name, phone: user.phone || "", duty_rate: user.duty_rate }), [pass, setPass] = useState({ current: "", new: "" });
  const [theme, setTheme] = useState("light"), [leaving, setLeaving] = useState(false), [password, setPassword] = useState("");
  useEffect(() => setTheme(store.get("sp_theme") || "light"), []);
  const save = async (body, done = "Saved.") => { try { setUser(await api("/me", { method: "PATCH", body })); say(done); } catch (e) { say(e.message, true); } };
  const look = (value) => { setTheme(value); store.set("sp_theme", value); document.documentElement.classList.toggle("dark", value === "dark" || (value === "system" && matchMedia("(prefers-color-scheme: dark)").matches)); };
  const changePassword = async (e) => { e.preventDefault(); try { const { token } = await api("/me/password", { method: "POST", body: pass }); store.set("sp_token", token); setPass({ current: "", new: "" }); say("Password changed. Other devices are logged out."); } catch (err) { say(err.message, true); } };
  const remove = async (e) => { e.preventDefault(); try { await api("/me/delete", { method: "POST", body: { password } }); logout(); router.push("/"); say("Your account is deleted."); } catch (err) { say(err.message, true); } };
  return (
    <><h1 className="mb-6 text-[28px] font-bold">Settings</h1><div className="grid items-start gap-5 xl:grid-cols-2">
      <Section title="Account information"><form className="grid gap-4" onSubmit={(e) => { e.preventDefault(); save({ name: me.name, phone: me.phone }); }}><Field label="Name"><input className="field" required minLength={2} maxLength={80} value={me.name} onChange={(e) => setMe({ ...me, name: e.target.value })} /></Field><Field label="Email"><input className="field opacity-70" readOnly value={user.email} /></Field><Field label="Phone (optional)"><input className="field" type="tel" maxLength={30} value={me.phone} onChange={(e) => setMe({ ...me, phone: e.target.value })} /></Field><button className="btn btn-main w-fit">Save</button></form></Section>
      <Section title="Currency and location" text="Used for every price you see."><Field label="Currency"><select className="field" value={user.currency} onChange={(e) => setPref("currency", e.target.value)}>{CURRENCIES.map((c) => <option key={c}>{c}</option>)}</select></Field><Field label="Delivery city"><select className="field" value={user.location} onChange={(e) => setPref("location", e.target.value)}>{CITIES.map((c) => <option key={c}>{c}</option>)}</select></Field>
        <form className="grid gap-2" onSubmit={(e) => { e.preventDefault(); save({ duty_rate: Number(me.duty_rate) }); }}><Field label="Estimated import duty for items from abroad (%)"><input className="field num" type="number" min="0" max="300" step="any" required value={me.duty_rate} onChange={(e) => setMe({ ...me, duty_rate: e.target.value })} /></Field><button className="btn btn-line btn-sm w-fit">Save duty rate</button></form></Section>
      <Section title="Notifications"><div className="flex items-center justify-between gap-4"><span><b className="font-medium">On the website</b><span className="block text-sm text-muted">Shown under the bell</span></span><Toggle label="Website notifications" on={user.app_alerts} onChange={(v) => save({ app_alerts: v })} /></div><div className="flex items-center justify-between gap-4"><span><b className="font-medium">By email</b><span className="block text-sm text-muted">{status && !status.email ? "Email sending is not set up on this server yet" : `Sent to ${user.email}`}</span></span><Toggle label="Email notifications" on={user.email_alerts} onChange={(v) => save({ email_alerts: v })} /></div></Section>
      <Section title="Language and appearance"><Field label="Language of menus and main headings"><select className="field" value={user.language} onChange={(e) => setPref("language", e.target.value)}><option value="en">English</option><option value="bn">বাংলা</option></select></Field><Field label="Appearance"><select className="field" value={theme} onChange={(e) => look(e.target.value)}><option value="light">Light</option><option value="dark">Dark</option><option value="system">Same as my device</option></select></Field></Section>
      <Section title="Password"><form className="grid gap-4" onSubmit={changePassword}><Field label="Current password"><input className="field" type="password" required autoComplete="current-password" value={pass.current} onChange={(e) => setPass({ ...pass, current: e.target.value })} /></Field><Field label="New password (at least 8 characters)"><input className="field" type="password" required minLength={8} autoComplete="new-password" value={pass.new} onChange={(e) => setPass({ ...pass, new: e.target.value })} /></Field><button className="btn btn-main w-fit">Change password</button></form></Section>
      <Section title="Delete account" text="This removes your alerts, saved items, comparisons and purchase history. It cannot be undone."><button className="btn btn-line w-fit !text-bad" onClick={() => setLeaving(true)}>Delete my account</button></Section>
    </div>{leaving && <Modal title="Delete your account?" onClose={() => setLeaving(false)}><form className="grid gap-4" onSubmit={remove}><p className="text-muted">Everything in your account will be gone for good.</p><Field label="Type your password to confirm"><input className="field" type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} /></Field><button className="btn bg-[#c01648] text-white">Delete forever</button></form></Modal>}</>
  );
}

export default function Account() {
  const { user, ready } = useApp();
  const tab = useSearchParams().get("tab") || "";
  if (!ready) return <Loading rows={3} className="h-40" />;
  if (!user) return <LoginFirst icon={CircleUserRound} title="Log in to see your account" text="Your alerts, saved items and settings are kept here." />;
  const here = `/account${tab ? `?tab=${tab}` : ""}`;
  return (
    <div className="grid grid-cols-[minmax(0,1fr)] items-start gap-6 lg:grid-cols-[220px_minmax(0,1fr)]"><nav aria-label="Account" className="card flex gap-1 overflow-x-auto p-2 lg:grid">{MENU.map(([name, href, Icon]) => <Link key={name} href={href} aria-current={href === here ? "page" : undefined} className={`flex flex-none items-center gap-3 rounded-lg px-3 py-2.5 font-medium hover:bg-soft ${href === here ? "bg-soft text-brand" : ""}`}><Icon size={18} />{name}</Link>)}</nav>
      <div className="min-w-0">{tab === "orders" ? <Orders /> : tab === "settings" ? <Settings user={user} /> : <Overview user={user} />}</div></div>
  );
}
