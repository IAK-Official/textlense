import { SENTIMENTS } from "@/lib/display";

// A thin bar split into positive, neutral and negative.
export default function SentimentBar({ sentiment }) {
  const text = SENTIMENTS.map(({ key, label }) => `${label} ${sentiment[key].percent}%`).join(", ");
  return (
    <div role="img" aria-label={text} title={text} className="flex h-2 gap-0.5 overflow-hidden rounded-full">
      {SENTIMENTS.filter(({ key }) => sentiment[key].count > 0).map(({ key, color }) => (
        <div key={key} style={{ width: `${sentiment[key].percent}%`, backgroundColor: color }} />
      ))}
    </div>
  );
}

export function SentimentLegend() {
  return (
    <ul className="flex flex-wrap gap-4 text-sm text-soft">
      {SENTIMENTS.map(({ key, label, color }) => (
        <li key={key} className="flex items-center gap-1.5">
          <span aria-hidden="true" className="size-3 rounded-sm" style={{ backgroundColor: color }} />
          {label}
        </li>
      ))}
    </ul>
  );
}
