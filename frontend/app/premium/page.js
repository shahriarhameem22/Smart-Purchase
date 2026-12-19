import { TextPage } from "@/components/text-page";
import { MessageForm } from "@/components/message-form";
export const metadata = { title: "Premium" };
export default function Page() { return <TextPage title="Premium is only an idea so far"><p>Everything on SmartPurchase is free today, and there is nothing to pay for. We are thinking about a plan with faster price checks, more alerts and longer price history.</p><p>Would you use it? Let us know and we'll count your vote.</p><MessageForm kind="premium" fixed="I am interested in Premium" button="I'm interested" /></TextPage>; }
