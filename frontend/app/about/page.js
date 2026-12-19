import Link from "next/link";
import { TextPage } from "@/components/text-page";
export const metadata = { title: "About us" };
export default function Page() {
  return <TextPage title="About SmartPurchase"><p>The price on a product page is rarely what you actually pay. SmartPurchase puts offers side by side and adds shipping, import duty and tax, so you can compare the total.</p>
    <p>It is a student project by team Triple Nested for the course CSE 242 at East Delta University, Chattogram.</p>
    <h2>Where the prices come from</h2><p>Only from sources the stores allow: their official services, product feeds they provide, and public pages their rules leave open to automated visits. We never show an invented price. If a store gives us no live data, we say so. The <Link href="/stores">More Stores</Link> page lists each one.</p>
    <h2>For store owners</h2><p>Our visitor is called <b>SmartPurchaseBot</b>. It obeys robots.txt, never uses a shop's search page, reads at most one page per second, and links buyers to your own product page. To change how we use your pages, or to be added, please <Link href="/contact">contact us</Link>.</p></TextPage>;
}
