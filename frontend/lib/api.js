export const API = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

// The browser may block storage (private mode), so every use is guarded.
export const store = {
  get(key) { try { return localStorage.getItem(key); } catch { return null; } },
  set(key, value) { try { value == null ? localStorage.removeItem(key) : localStorage.setItem(key, value); } catch {} },
};

export async function api(path, { method = "GET", body } = {}) {
  const token = store.get("sp_token");
  let response;
  try {
    response = await fetch(`${API}/api${path}`, {
      method,
      headers: { ...(body && { "Content-Type": "application/json" }), ...(token && { Authorization: `Bearer ${token}` }) },
      body: body && JSON.stringify(body),
    });
  } catch {
    throw Object.assign(new Error("We can't reach the server. Check your internet connection and try again."), { status: 0 });
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && token && !path.startsWith("/auth")) window.dispatchEvent(new Event("sp-logout"));
    throw Object.assign(new Error(typeof data?.detail === "string" ? data.detail : "Something went wrong. Please try again."), { status: response.status });
  }
  return data;
}
