"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Search } from "lucide-react";
import { useApp } from "@/lib/app";

export function SearchBox({ value = "", children, placeholder = "Search for products, e.g. iPhone 15 or earbuds under 5000" }) {
  const router = useRouter(), { t } = useApp();
  const [text, setText] = useState(value);
  useEffect(() => setText(value), [value]);
  return (
    <form role="search" onSubmit={(e) => { e.preventDefault(); if (text.trim().length > 1) router.push(`/compare?q=${encodeURIComponent(text.trim())}`); }}
      className="flex flex-wrap items-center gap-2 rounded-xl border bg-card p-1.5 shadow-sm">
      <span className="flex min-w-52 flex-1 items-center gap-2.5 pl-3"><Search size={20} className="flex-none text-muted" />
        <input aria-label="Search for products" value={text} maxLength={200} onChange={(e) => setText(e.target.value)} placeholder={placeholder} className="h-11 w-full bg-transparent outline-none placeholder:text-muted" /></span>
      {children}<button className="btn btn-main max-sm:w-full">{t("Search")}</button>
    </form>
  );
}
