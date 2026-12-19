"use client";
import { useState } from "react";
import { Bell, ExternalLink } from "lucide-react";
import { useApp, useData } from "@/lib/app";
import { api } from "@/lib/api";
import { Loading, Modal, PageTitle, Problem, StoreMark } from "@/components/ui";

const TAGS = { live: ["Live prices", "bg-good-soft text-good"], not_connected: ["No live prices yet", "bg-warn-soft text-warn"], planned: ["Planned", "bg-soft text-muted"] };
const FILTERS = { All: () => true, Bangladesh: (s) => s.country === "Bangladesh", International: (s) => s.country !== "Bangladesh", "Not connected": (s) => s.status !== "live" };

export default function Stores() {
  const { user, say } = useApp();
  const { data, error, waiting, mutate } = useData("/stores");
  const [filter, setFilter] = useState("All"), [ask, setAsk] = useState(null), [email, setEmail] = useState("");
  const notify = async (store, address) => { try { await api("/messages", { method: "POST", body: { kind: "store", text: `Tell me when ${store.name} is connected`, email: address || null } }); say(`Thanks. We noted your interest in ${store.name}.`); setAsk(null); } catch (e) { say(e.message, true); } };
  return (
    <><PageTitle title="More Stores" text="Where our live prices come from, and what each store still needs." />
      <div className="mb-6 flex flex-wrap gap-2">{Object.keys(FILTERS).map((f) => <button key={f} aria-pressed={filter === f} onClick={() => setFilter(f)} className={`chip ${filter === f ? "chip-on" : ""}`}>{f}</button>)}</div>
      {error ? <Problem error={error} retry={mutate} /> : waiting ? <Loading rows={6} className="h-52" grid="sm:grid-cols-2 lg:grid-cols-3" />
        : <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">{data?.filter(FILTERS[filter]).map((s) => <article key={s.id} className="card flex flex-col p-6"><div className="flex items-center gap-4"><StoreMark {...s} size={46} /><div><h2 className="font-bold">{s.name}</h2><p className="text-sm text-muted">{s.country}</p></div></div>
          <span className={`tag mt-4 w-fit ${TAGS[s.status][1]}`}>{TAGS[s.status][0]}</span><p className="mb-5 mt-2 text-sm text-muted">{s.message || "Connected."}</p>
          <div className="mt-auto flex flex-wrap gap-x-5 gap-y-2"><a className="link inline-flex items-center gap-1" href={s.site} target="_blank" rel="noopener noreferrer">{s.status === "live" ? "Shop now" : "Visit store"}<ExternalLink size={15} /></a>{s.status !== "live" && <button className="link inline-flex items-center gap-1" onClick={() => (user ? notify(s) : setAsk(s))}><Bell size={15} />I want this store</button>}</div></article>)}</div>}
      {ask && <Modal title={`Interested in ${ask.name}?`} onClose={() => setAsk(null)}><form className="grid gap-4" onSubmit={(e) => { e.preventDefault(); notify(ask, email); }}><label className="grid gap-1.5 font-medium">Your email<input className="field" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} /></label><button className="btn btn-main">Send</button></form></Modal>}
    </>
  );
}
