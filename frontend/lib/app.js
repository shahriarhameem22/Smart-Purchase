"use client";
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import useSWR, { SWRConfig, useSWRConfig } from "swr";
import { api, store } from "./api";
import { translate } from "./i18n";

const Context = createContext(null);
export const useApp = () => useContext(Context);

function Inner({ children }) {
  const router = useRouter(), path = usePathname();
  const { mutate } = useSWRConfig();
  const [ready, setReady] = useState(false);
  const [user, setUser] = useState(null);
  const [prefs, setPrefs] = useState({ currency: "BDT", location: "Chattogram", language: "en" });
  const [toast, setToast] = useState(null);
  const [alertFor, setAlertFor] = useState(null);

  const say = useCallback((text, bad) => setToast({ text, bad, id: Math.random() }), []);
  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), 4500);
    return () => clearTimeout(timer);
  }, [toast]);

  const logout = useCallback(() => {
    store.set("sp_token", null);
    setUser(null);
    mutate(() => true, undefined, { revalidate: false });
  }, [mutate]);

  useEffect(() => {
    const saved = { currency: store.get("sp_currency"), location: store.get("sp_location"), language: store.get("sp_language") };
    setPrefs((p) => ({ currency: saved.currency || p.currency, location: saved.location || p.location, language: saved.language || p.language }));
    if (store.get("sp_token")) api("/me").then(setUser).catch(() => {}).finally(() => setReady(true));
    else setReady(true);
    const out = () => { logout(); say("Please log in again."); };
    window.addEventListener("sp-logout", out);
    return () => window.removeEventListener("sp-logout", out);
  }, [logout, say]);

  useEffect(() => {
    if (user) setPrefs({ currency: user.currency, location: user.location, language: user.language });
  }, [user]);
  useEffect(() => { document.documentElement.lang = prefs.language; }, [prefs.language]);

  const setPref = useCallback((key, value) => {
    setPrefs((p) => ({ ...p, [key]: value }));
    store.set(`sp_${key}`, value);
    if (user) api("/me", { method: "PATCH", body: { [key]: value } }).then(setUser).catch((e) => say(e.message, true));
  }, [user, say]);

  const needUser = useCallback(() => {
    if (user) return true;
    say("Please log in to do that.");
    router.push(`/login?next=${encodeURIComponent(path + window.location.search)}`);
    return false;
  }, [user, path, router, say]);

  const login = useCallback((data) => { store.set("sp_token", data.token); setUser(data.user); }, []);
  // Reload every list that belongs to the user
  const reloadMine = useCallback(() => mutate((key) => typeof key === "string" && /^\/(saved|alerts|comparisons|orders|notifications|me\/summary)/.test(key)), [mutate]);

  const value = useMemo(() => ({ ready, user, setUser, login, logout, ...prefs, setPref, say, toast, setToast, needUser, reloadMine, alertFor, setAlertFor, t: translate(prefs.language) }),
    [ready, user, login, logout, prefs, setPref, say, toast, needUser, reloadMine, alertFor]);
  return <Context.Provider value={value}>{children}</Context.Provider>;
}

export function AppProvider({ children }) {
  return (
    <SWRConfig value={{ fetcher: (path) => api(path), revalidateOnFocus: false, shouldRetryOnError: (e) => e.status === 0, errorRetryCount: 2 }}>
      <Inner>{children}</Inner>
    </SWRConfig>
  );
}

/** Load data. mine = only when logged in. Adds the chosen currency to the address when priced is set. */
export function useData(path, { mine, priced, ...options } = {}) {
  const { ready, user, currency } = useApp();
  const key = path && ready && (!mine || user) ? path + (priced ? `${path.includes("?") ? "&" : "?"}currency=${currency}` : "") : null;
  const result = useSWR(key, options);
  return { ...result, waiting: !!path && (!ready || (!!key && !result.data && !result.error)) };
}

export function useSaved() {
  const { needUser, say, reloadMine } = useApp();
  const { data } = useData("/saved", { mine: true, priced: true });
  const ids = useMemo(() => new Set((data || []).map((s) => s.listing.id)), [data]);
  const toggle = async (listing) => {
    if (!needUser()) return;
    try {
      if (ids.has(listing.id)) { await api(`/saved/${listing.id}`, { method: "DELETE" }); say("Removed from saved items."); }
      else { await api("/saved", { method: "POST", body: { listing_id: listing.id } }); say("Saved."); }
      reloadMine();
    } catch (e) { say(e.message, true); }
  };
  return { ids, toggle };
}
