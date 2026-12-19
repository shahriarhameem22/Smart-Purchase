import Link from "next/link";
import { TextPage } from "@/components/text-page";
export const metadata = { title: "Privacy" };
export default function Page() {
  return <TextPage title="Privacy"><h2>What we keep</h2><ul><li>Your name, email, phone (only if you add it) and settings.</li><li>Your password, stored only in a scrambled form that we cannot read.</li><li>Your alerts, saved items, comparisons, recorded purchases and messages to us.</li><li>Your internet address for about a minute, to stop misuse.</li></ul>
    <h2>What we don't do</h2><ul><li>We don't sell your data and we don't show ads.</li><li>We never see your card or payment details. You pay at the store.</li></ul>
    <h2>Other companies</h2><p>The website runs on Vercel and Render. If email alerts are set up, Brevo delivers them. Product photos load straight from the stores. If an AI service is connected to SmartBot, your chat message is sent to it, so please don't type private details.</p>
    <h2>In your browser</h2><p>We store your login and your choices for currency, city, language and appearance. There are no tracking cookies.</p><h2>Deleting your data</h2><p>Open <Link href="/account?tab=settings">Settings</Link> and choose “Delete my account”.</p></TextPage>;
}
