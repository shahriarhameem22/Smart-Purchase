"use client";
import { useState } from "react";
import { useApp } from "@/lib/app";
import { api } from "@/lib/api";
export function MessageForm({ kind, label, button, fixed }) {
  const { user, say } = useApp();
  const [text, setText] = useState(""), [email, setEmail] = useState(""), [done, setDone] = useState(false);
  if (done) return <p role="status" className="rounded-xl bg-good-soft p-4 font-medium text-good">Thank you. We have your message.</p>;
  const send = async (e) => { e.preventDefault(); try { await api("/messages", { method: "POST", body: { kind, text: fixed || text, email: email || null } }); setDone(true); } catch (err) { say(err.message, true); } };
  return <form onSubmit={send} className="grid gap-4">{!fixed && <label className="grid gap-1.5 font-medium">{label}<textarea className="field min-h-36" required minLength={2} maxLength={2000} value={text} onChange={(e) => setText(e.target.value)} /></label>}
    {!user && <label className="grid gap-1.5 font-medium">Your email{!fixed && " (if you want an answer)"}<input className="field" type="email" required={!!fixed} autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} /></label>}<button className="btn btn-main w-fit">{button}</button></form>;
}
