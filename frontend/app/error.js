"use client";
export default function ErrorPage({ reset }) {
  return <div className="card grid justify-items-center gap-3 px-6 py-20 text-center"><h1 className="text-2xl font-bold">This page had a problem</h1><p className="text-muted">Nothing you saved is lost.</p><button onClick={() => reset()} className="btn btn-main mt-2">Try again</button></div>;
}
