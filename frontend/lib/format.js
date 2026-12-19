export const SYMBOLS = { BDT: "৳", USD: "$", EUR: "€", GBP: "£", INR: "₹", AED: "AED ", SAR: "SAR ", CNY: "CN¥", JPY: "JP¥", CAD: "C$", AUD: "A$", SGD: "S$", MYR: "RM ", PKR: "Rs " };
export const CURRENCIES = Object.keys(SYMBOLS);
export const CITIES = ["Dhaka", "Chattogram", "Sylhet", "Khulna", "Rajshahi", "Barishal", "Rangpur", "Mymensingh", "Gazipur"];

export function money(value, currency = "BDT") {
  if (value == null) return "Not available";
  const digits = currency === "BDT" || currency === "JPY" ? 0 : 2;
  return (SYMBOLS[currency] ?? `${currency} `) + value.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}
export function ago(iso) {
  if (!iso) return "";
  const minutes = Math.round((Date.now() - new Date(iso)) / 60000);
  if (minutes < 2) return "just now";
  if (minutes < 60) return `${minutes} minutes ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} hour${hours > 1 ? "s" : ""} ago`;
  const days = Math.round(hours / 24);
  return `${days} day${days > 1 ? "s" : ""} ago`;
}
export const date = (iso) => new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
export function delivery(o) {
  if (o.delivery_max == null) return "Not given";
  return o.delivery_min != null && o.delivery_min !== o.delivery_max ? `${o.delivery_min}–${o.delivery_max} days` : `Up to ${o.delivery_max} days`;
}
export const stock = (o) => (o.in_stock === true ? "In stock" : o.in_stock === false ? "Out of stock" : "Not given");
export const discount = (o) => (o.cost?.old_price > o.cost?.price ? Math.round((1 - o.cost.price / o.cost.old_price) * 100) : 0);
export function deliveryNote(o, city) {
  if (o.store.id === "startech") return ["Dhaka", "Gazipur", "Rangpur", "Chattogram", "Khulna"].includes(city)
    ? `Star Tech delivers in ${city} with its own team in most areas.` : `Star Tech sends orders to ${city} by courier.`;
  return o.store.international ? `Sent from abroad to ${city}. Customs decides the final duty.` : "";
}
