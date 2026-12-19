import { Suspense } from "react";
import Account from "./account";
export const metadata = { title: "Your account" };
export default function Page() { return <Suspense><Account /></Suspense>; }
