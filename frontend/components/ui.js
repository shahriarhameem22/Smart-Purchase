"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Check, CircleAlert, Package, Star, X } from "lucide-react";
import { useApp } from "@/lib/app";

export function Photo({ src, alt, className = "", size = 40 }) {
  const [bad, setBad] = useState(false);
  useEffect(() => setBad(false), [src]);
  return (
    <div className={`grid place-items-center overflow-hidden rounded-xl ${src && !bad ? "bg-white" : "bg-soft"} ${className}`}>
      {src && !bad
        ? <img src={src} alt={alt} loading="lazy" referrerPolicy="no-referrer" onError={() => setBad(true)} className="h-full w-full object-contain p-2" />
        : <Package size={size} strokeWidth={1.3} className="text-muted" aria-label="No photo" />}
    </div>
  );
}

const COLORS = { startech: "#1f3fb5", applegadgets: "#b84a00", gadgetandgear: "#22252b", techland: "#17408b", skyland: "#1b5fd0", daraz: "#d9480f", amazon: "#1d2733", ebay: "#b3122a", aliexpress: "#c4290a", alibaba: "#b45309", walmart: "#0b5cad" };
export function StoreMark({ id, name, size = 22 }) {
  return <span aria-hidden className="grid flex-none place-items-center rounded-md font-bold text-white" style={{ width: size, height: size, fontSize: size * 0.55, background: COLORS[id] || "#0f766e" }}>{name[0]}</span>;
}
export const StoreName = ({ store }) => <span className="inline-flex min-w-0 items-center gap-2 text-sm"><StoreMark {...store} /><span className="truncate">{store.name}</span></span>;

export function Rating({ value, reviews }) {
  if (!value) return <span className="text-sm text-muted">No rating given</span>;
  return <span className="inline-flex items-center gap-1 text-sm"><Star size={15} className="fill-amber-400 text-amber-400" aria-label="Rating" /><b className="font-semibold">{value}</b>{reviews ? <span className="text-muted">({reviews.toLocaleString()})</span> : null}</span>;
}

export function Toggle({ on, onChange, label }) {
  return (
    <button type="button" role="switch" aria-checked={on} aria-label={label} onClick={() => onChange(!on)}
      className={`relative h-6 w-11 flex-none rounded-full transition-colors ${on ? "bg-[#0a66f5]" : "bg-slate-400/60"}`}>
      <span className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-all ${on ? "left-[22px]" : "left-0.5"}`} />
    </button>
  );
}

export function Modal({ title, onClose, children }) {
  const ref = useRef(null);
  useEffect(() => { const d = ref.current; d.showModal(); return () => d.close(); }, []);
  return (
    <dialog ref={ref} onCancel={(e) => { e.preventDefault(); onClose(); }} onClick={(e) => e.target === ref.current && onClose()}
      className="m-auto w-[min(460px,calc(100vw-32px))] rounded-2xl bg-card p-0 text-ink shadow-2xl">
      <div className="p-6">
        <div className="mb-4 flex items-start justify-between gap-4"><h2 className="text-xl font-bold">{title}</h2>
          <button onClick={onClose} aria-label="Close" className="-m-2 rounded-lg p-2 text-muted hover:bg-soft"><X size={20} /></button></div>
        {children}
      </div>
    </dialog>
  );
}

export function Empty({ icon: Icon = Package, title, text, children }) {
  return (
    <div className="card grid justify-items-center gap-2 px-6 py-14 text-center">
      <Icon size={38} strokeWidth={1.4} className="text-brand" /><h2 className="text-lg font-bold">{title}</h2>
      {text && <p className="max-w-md text-muted">{text}</p>}{children && <div className="mt-3 flex flex-wrap justify-center gap-3">{children}</div>}
    </div>
  );
}

export function Problem({ error, retry }) {
  return <Empty icon={CircleAlert} title="This didn't load" text={error.message}>{retry && <button className="btn btn-main" onClick={() => retry()}>Try again</button>}</Empty>;
}

/** Grey boxes while loading. After 6 seconds it explains why (the free server sleeps when unused). */
export function Loading({ rows = 3, className = "h-28", grid = "", text }) {
  const [slow, setSlow] = useState(false);
  useEffect(() => { const t = setTimeout(() => setSlow(true), 6000); return () => clearTimeout(t); }, []);
  return (
    <div role="status" aria-live="polite">
      <p className={`mb-3 text-sm text-muted ${slow || text ? "" : "sr-only"}`}>{slow ? "Still working. If nobody has visited for a while, the server needs about a minute to wake up." : text || "Loading"}</p>
      <div className={`grid gap-4 ${grid}`}>{Array.from({ length: rows }, (_, i) => <div key={i} className={`shimmer rounded-2xl ${className}`} />)}</div>
    </div>
  );
}

export function LoginFirst({ icon, title, text }) {
  const next = typeof window === "undefined" ? "/" : window.location.pathname;
  return <Empty icon={icon} title={title} text={text}><Link className="btn btn-main" href={`/login?next=${next}`}>Log in</Link><Link className="btn btn-line" href={`/signup?next=${next}`}>Create account</Link></Empty>;
}

export function PageTitle({ title, text, children }) {
  const { t } = useApp();
  return <div className="mb-6 flex flex-wrap items-end justify-between gap-4"><div><h1 className="text-[28px] font-bold leading-tight">{t(title)}</h1>{text && <p className="mt-1 text-muted">{t(text)}</p>}</div>{children}</div>;
}

export function Toast() {
  const { toast, setToast } = useApp();
  return (
    <div aria-live="polite" className="fixed bottom-24 left-1/2 z-50 w-max max-w-[calc(100vw-32px)] -translate-x-1/2">
      {toast && <div key={toast.id} className="flex items-center gap-3 rounded-xl bg-[#0b1f3f] px-4 py-3 font-medium text-white shadow-xl">
        {toast.bad ? <CircleAlert size={19} className="flex-none text-rose-300" /> : <Check size={19} className="flex-none text-emerald-300" />}{toast.text}
        <button onClick={() => setToast(null)} aria-label="Close message"><X size={17} /></button></div>}
    </div>
  );
}
