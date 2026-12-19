import { Suspense } from "react";
import Compare from "./compare";
import { Loading } from "@/components/ui";
export const metadata = { title: "Compare products" };
export default function Page() { return <Suspense fallback={<Loading rows={4} className="h-80" grid="sm:grid-cols-2 lg:grid-cols-4" />}><Compare /></Suspense>; }
