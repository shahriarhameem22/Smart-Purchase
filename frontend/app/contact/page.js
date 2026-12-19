import { TextPage } from "@/components/text-page";
import { MessageForm } from "@/components/message-form";
export const metadata = { title: "Contact and feedback" };
export default function Page() { return <TextPage title="Contact and feedback"><p>Found a wrong price, a bug, or have an idea? Tell us. For a question about an order, please contact the store you bought from.</p><MessageForm kind="feedback" label="Your message" button="Send message" /></TextPage>; }
