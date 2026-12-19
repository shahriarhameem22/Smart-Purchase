"use client";
import { Bot, RotateCcw } from "lucide-react";
import { ChatBox, QUESTIONS, useChat } from "@/components/chat";
export default function Chat() {
  const chat = useChat();
  return (
    <div className="grid items-start gap-5 lg:grid-cols-[290px_minmax(0,1fr)]">
      <aside className="card p-5"><h1 className="text-xl font-bold">Chat with SmartBot</h1><p className="mb-5 mt-1 text-muted">Ask anything about products, prices or deals.</p><h2 className="mb-3 text-sm font-semibold">Suggested questions</h2>
        <div className="flex flex-wrap gap-2 lg:grid">{[...QUESTIONS, "Compare iPhone 15 and iPhone 16"].map((q) => <button key={q} disabled={chat.busy} onClick={() => chat.send(q)} className="chip !whitespace-normal !rounded-xl py-2 text-left">{q}</button>)}</div></aside>
      <section aria-label="Conversation" className="card flex h-[calc(100dvh-180px)] min-h-[480px] flex-col"><header className="flex items-center gap-3 border-b p-4"><span className="grid h-10 w-10 place-items-center rounded-full bg-soft text-brand"><Bot size={22} /></span><div className="flex-1"><b>SmartBot</b><p className="text-sm text-muted">Answers only from live store data</p></div><button className="btn btn-line btn-sm" onClick={chat.clear}><RotateCcw size={15} />New chat</button></header><ChatBox {...chat} wide /></section>
    </div>
  );
}
