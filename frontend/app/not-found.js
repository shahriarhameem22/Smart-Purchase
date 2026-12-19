import Link from "next/link";
export default function NotFound() {
  return <div className="card grid justify-items-center gap-3 px-6 py-20 text-center"><h1 className="text-2xl font-bold">We can't find this page</h1><p className="text-muted">The address may be wrong, or the page has moved.</p><Link href="/" className="btn btn-main mt-2">Go to the home page</Link></div>;
}
