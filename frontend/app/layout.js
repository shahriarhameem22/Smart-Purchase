import "@fontsource-variable/figtree";
import "./globals.css";
import { AppProvider } from "@/lib/app";
import { Footer, Header } from "@/components/shell";
import { ChatBubble } from "@/components/chat";
import { AlertDialog } from "@/components/product";
import { Toast } from "@/components/ui";

export const metadata = {
  title: { default: "SmartPurchase: better prices, smarter choices", template: "%s | SmartPurchase" },
  description: "Compare live product prices with shipping, import duty and tax included.",
};
export const viewport = { themeColor: [{ media: "(prefers-color-scheme: light)", color: "#ffffff" }, { media: "(prefers-color-scheme: dark)", color: "#111f37" }] };

// Runs before the first paint so dark mode does not flash white
const theme = `try{var t=localStorage.getItem("sp_theme");if(t==="dark"||(t==="system"&&matchMedia("(prefers-color-scheme: dark)").matches))document.documentElement.classList.add("dark")}catch(e){}`;

export default function Layout({ children }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: theme }} /></head>
      <body className="flex min-h-dvh flex-col font-sans antialiased">
        <AppProvider><Header /><main className="wrap flex-1 py-8">{children}</main><Footer /><ChatBubble /><AlertDialog /><Toast /></AppProvider>
      </body>
    </html>
  );
}
