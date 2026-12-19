"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Eye, EyeOff } from "lucide-react";
import { useApp } from "@/lib/app";
import { api } from "@/lib/api";

export default function AuthForm({ signup }) {
  const { login, user, ready, say } = useApp();
  const router = useRouter(), wanted = useSearchParams().get("next") || "/account";
  const next = /^\/(?![/\\])/.test(wanted) ? wanted : "/account"; // only pages of this website
  const [form, setForm] = useState({ name: "", email: "", password: "" }), [error, setError] = useState(""), [busy, setBusy] = useState(false), [show, setShow] = useState(false);
  useEffect(() => { if (ready && user) router.replace(next); }, [ready, user, next, router]);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError("");
    try { const data = await api(signup ? "/auth/signup" : "/auth/login", { method: "POST", body: signup ? form : { email: form.email, password: form.password } }); login(data); say(signup ? `Welcome, ${data.user.name}!` : "You are logged in."); }
    catch (err) { setError(err.message); setBusy(false); }
  };
  return (
    <div className="card mx-auto max-w-md p-7 sm:p-9"><h1 className="text-2xl font-bold">{signup ? "Create your account" : "Log in"}</h1><p className="mb-6 mt-1 text-muted">{signup ? "Save products, set price alerts and keep your history." : "Welcome back to SmartPurchase."}</p>
      <form onSubmit={submit} className="grid gap-4">
        {signup && <label className="grid gap-1.5 font-medium">Name<input className="field" required minLength={2} maxLength={80} autoComplete="name" value={form.name} onChange={set("name")} /></label>}
        <label className="grid gap-1.5 font-medium">Email<input className="field" type="email" required autoComplete="email" value={form.email} onChange={set("email")} /></label>
        <label className="grid gap-1.5 font-medium">Password<span className="relative"><input className="field !pr-12" type={show ? "text" : "password"} required minLength={signup ? 8 : 1} maxLength={128} autoComplete={signup ? "new-password" : "current-password"} value={form.password} onChange={set("password")} /><button type="button" aria-label={show ? "Hide password" : "Show password"} className="absolute right-1 top-1 rounded-lg p-2 text-muted" onClick={() => setShow(!show)}>{show ? <EyeOff size={18} /> : <Eye size={18} />}</button></span>{signup && <span className="text-sm font-normal text-muted">At least 8 characters.</span>}</label>
        {error && <p role="alert" className="rounded-xl bg-bad-soft px-4 py-3 text-bad">{error}</p>}
        <button className="btn btn-main mt-1" disabled={busy}>{busy ? "One moment..." : signup ? "Create account" : "Log in"}</button></form>
      <p className="mt-6 text-center text-muted">{signup ? "Already have an account?" : "New here?"} <Link className="link" href={`${signup ? "/login" : "/signup"}?next=${encodeURIComponent(next)}`}>{signup ? "Log in" : "Create an account"}</Link></p></div>
  );
}
