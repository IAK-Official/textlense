// The white box around every dashboard section.
export default function Card({ title, note, action, children, id }) {
  return (
    <section id={id} className="rounded-3xl border border-line bg-white p-6 shadow-sm">
      {title && (
        <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="text-xl font-bold">{title}</h2>
            {note && <p className="mt-1 max-w-3xl text-sm text-soft">{note}</p>}
          </div>
          {action}
        </div>
      )}
      {children}
    </section>
  );
}
