export function TextPage({ title, children }) {
  return <article className="card mx-auto max-w-3xl space-y-4 p-7 leading-relaxed sm:p-10 [&_a]:font-semibold [&_a]:text-brand [&_h2]:pt-3 [&_h2]:text-xl [&_h2]:font-bold [&_li]:mb-1.5 [&_ul]:list-disc [&_ul]:pl-5"><h1 className="text-3xl font-bold">{title}</h1>{children}</article>;
}
