"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Bot, MessageCircle, Send, X } from "lucide-react";
import { useApp } from "@/lib/app";
import { api } from "@/lib/api";
import { delivery, money } from "@/lib/format";
import { Photo, StoreName } from "./ui";

export const QUESTIONS = ["Cheapest wireless earbuds under 5000 BDT", "Show me laptops under 1 lakh", "Best phone under 20000", "Which store delivers fastest?"];
const HELLO = { from: "bot", reply: "Hi! I'm SmartBot. I can find products, compare prices and start price alerts. Every price I show comes from a store's live data.", products: [], suggestions: [] };
let remembered = [HELLO]; // keeps the talk while moving between pages

export function useChat() {
  const { currency } = useApp();
  const [talk, setTalk] = useState(remembered), [busy, setBusy] = useState(false);
  useEffect(() => { remembered = talk; }, [talk]);
  const send = async (message) => {
    message = message.trim();
    if (!message || busy) return;
    const last = [...talk].reverse().find((m) => m.products?.length);
    setTalk((t) => [...t, { from: "me", reply: message }]);
    setBusy(true);
    try {
      const data = await api("/chat", { method: "POST", body: { message: message.slice(0, 500), currency, last_ids: last ? last.products.map((p) => p.id) : [] } });
      setTalk((t) => [...t, { from: "bot", ...data }]);
    } catch (e) { setTalk((t) => [...t, { from: "bot", reply: e.message, products: [], suggestions: [] }]); }
    setBusy(false);
  };
  return { talk, busy, send, clear: () => setTalk([HELLO]) };
}

export function ChatBox({ talk, busy, send, wide }) {
  const { setAlertFor, needUser } = useApp();
  const router = useRouter();
  const [text, setText] = useState("");
  const list = useRef(null);
  useEffect(() => { list.current.scrollTo({ top: list.current.scrollHeight, behavior: "smooth" }); }, [talk, busy]);
  const act = (m) => {
    if (m.action.type === "alert") { const item = talk.flatMap((x) => x.products || []).find((p) => p.id === m.action.listing_id); if (item && needUser()) setAlertFor(item); }
    else router.push(m.action.type === "compare" ? `/compare?ids=${m.action.ids.join(",")}` : `/compare?q=${encodeURIComponent(m.action.query)}`);
  };
  return (
    <>
      <div ref={list} role="log" aria-label="Chat with SmartBot" className="flex-1 space-y-4 overflow-y-auto p-4">
        {talk.map((m, i) => m.from === "me"
          ? <p key={i} className="ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-md bg-[#0a66f5] px-4 py-2.5 text-white">{m.reply}</p>
          : <div key={i} className="flex gap-2.5"><span className="mt-0.5 grid h-8 w-8 flex-none place-items-center rounded-full bg-soft text-brand"><Bot size={18} /></span>
            <div className="min-w-0 flex-1 space-y-3"><p className="w-fit whitespace-pre-line rounded-2xl rounded-tl-md bg-soft px-4 py-2.5">{m.reply}</p>
              {m.products?.length > 0 && <div className={`grid gap-2 ${wide ? "sm:grid-cols-2 xl:grid-cols-3" : ""}`}>{m.products.slice(0, wide ? 6 : 3).map((p) => (
                <Link key={p.id} href={`/product/${p.id}`} className="card flex gap-3 p-3 hover:bg-soft"><Photo src={p.image} alt="" className="h-14 w-14 flex-none" size={22} />
                  <span className="min-w-0 text-sm"><span className="line-clamp-2 font-semibold leading-snug">{p.name}</span><b className="num block">{money(p.cost?.total, p.cost?.currency)}</b><StoreName store={p.store} />{p.delivery_max != null && <span className="block text-muted">Delivery: {delivery(p)}</span>}</span></Link>))}</div>}
              {m.action && <button className="btn btn-line btn-sm" onClick={() => act(m)}>{{ alert: "Choose target price", compare: "Open comparison", search: "See all results" }[m.action.type]}</button>}
              {i === talk.length - 1 && m.suggestions?.length > 0 && <div className="flex flex-wrap gap-2">{m.suggestions.map((s) => <button key={s} className="chip !whitespace-normal text-left" onClick={() => send(s)}>{s}</button>)}</div>}
            </div></div>)}
        {busy && <p className="pl-10 text-sm text-muted" role="status">Checking the stores...</p>}
      </div>
      <form className="flex gap-2 border-t p-3" onSubmit={(e) => { e.preventDefault(); send(text); setText(""); }}>
        <input className="field" aria-label="Your message" placeholder="Type your message" maxLength={500} value={text} onChange={(e) => setText(e.target.value)} />
        <button className="btn btn-main !px-3.5" aria-label="Send" disabled={busy || !text.trim()}><Send size={18} /></button>
      </form>
    </>
  );
}

export function ChatBubble() {
  const path = usePathname();
  const [open, setOpen] = useState(false);
  useEffect(() => { const show = () => setOpen(true); window.addEventListener("sp-chat", show); return () => window.removeEventListener("sp-chat", show); }, []);
  if (path === "/chat") return null;
  if (!open) return <button onClick={() => setOpen(true)} className="fixed bottom-5 right-5 z-40 flex h-14 items-center gap-2 rounded-full bg-[#0a66f5] px-5 font-semibold text-white shadow-xl shadow-blue-900/25 hover:bg-[#0752cc]" aria-label="Open the AI Shopping Assistant"><MessageCircle size={22} /><span className="hidden sm:inline">Ask SmartBot</span></button>;
  return <Panel close={() => setOpen(false)} />;
}
function Panel({ close }) {
  const chat = useChat();
  return (
    <section aria-label="AI Shopping Assistant" className="fixed inset-x-3 bottom-3 z-40 flex h-[min(600px,calc(100dvh-90px))] flex-col rounded-2xl border bg-card shadow-2xl sm:inset-x-auto sm:right-5 sm:w-[390px]">
      <header className="flex items-center gap-3 border-b p-4"><Bot className="text-brand" /><h2 className="flex-1 font-bold">AI Shopping Assistant</h2><Link href="/chat" onClick={close} className="link text-sm">Full page</Link><button onClick={close} aria-label="Close the assistant" className="rounded-lg p-1.5 hover:bg-soft"><X size={20} /></button></header>
      {chat.talk.length === 1 && <div className="flex flex-wrap gap-2 px-4 pt-4">{QUESTIONS.slice(0, 3).map((q) => <button key={q} className="chip !whitespace-normal text-left" onClick={() => chat.send(q)}>{q}</button>)}</div>}
      <ChatBox {...chat} />
    </section>
  );
}
