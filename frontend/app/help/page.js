import Link from "next/link";
import { TextPage } from "@/components/text-page";
export const metadata = { title: "Help" };
const QA = [
  ["Can I buy on SmartPurchase?", "No. We help you choose, then send you to the store's own page. The store takes the payment, delivers the product and handles returns."],
  ["How is the total cost worked out?", "Product price, plus shipping when the store tells us, plus estimated import duty for items sent from abroad. If a store does not publish its delivery charge, we say so and leave it out of the total."],
  ["Is the import duty exact?", "No. It is an estimate at 20% unless you change it in your settings. Real duty depends on the product and is decided by Bangladesh Customs. Some products, such as phones, can be charged much more."],
  ["How is the lowest price chosen?", "We find the same model at every connected store and put the lowest total cost first. Sold-out and pre-order offers don't count as the lowest. If only one store sells a product, we say so."],
  ["Why is the same phone much cheaper at one shop?", "Shops can sell different versions: another storage size, another region, or an unofficial import without the maker's warranty in Bangladesh. Open both pages and check before you buy."],
  ["How fresh are the prices?", "A search asks the connected stores again if our last answer is more than 15 minutes old. Every product shows when its price was last checked."],
  ["When do I get a price alert?", "When our regular check finds the price at or below your target, or a sold-out product back in stock. You see it under the bell. If email is set up on this server, you get an email too."],
  ["Why is there no live price from Daraz or Amazon?", "Daraz has no public product service and does not allow automated searches. Amazon opens its service only to approved affiliates with recent sales. We connect a store only with its permission."],
  ["Does SmartBot make up prices?", "No. It searches the same live data as the rest of the website. If it finds nothing, it tells you."]];
export default function Page() {
  return <TextPage title="Help"><h2 id="how">How it works</h2><p>Search for a product, compare the total cost, then buy from the store you like best. Not ready to buy? Set a <Link href="/alerts">price alert</Link> and we'll keep watching.</p><h2>Common questions</h2>
    {QA.map(([q, a]) => <details key={q} className="rounded-xl border p-4"><summary className="font-semibold">{q}</summary><p className="mt-2 text-muted">{a}</p></details>)}<p>Still stuck? <Link href="/contact">Send us a message</Link> or ask <Link href="/chat">SmartBot</Link>.</p></TextPage>;
}
