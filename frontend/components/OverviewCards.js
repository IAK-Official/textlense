import { formatNumber } from "@/lib/display";

export default function OverviewCards({ overview }) {
  const cards = [
    { label: "Comments analysed", value: formatNumber(overview.total_comments) },
    { label: "Positive", value: `${overview.sentiment.positive.percent}%` },
    { label: "Negative", value: `${overview.sentiment.negative.percent}%` },
    { label: "Topics found", value: overview.topic_count },
    { label: "Comments to check", value: formatNumber(overview.flagged_comments) },
  ];
  return (
    <dl className="grid grid-cols-2 gap-4 md:grid-cols-5">
      {cards.map((card) => (
        <div key={card.label} className="rounded-3xl border border-line bg-white p-5 shadow-sm">
          <dt className="text-sm text-soft">{card.label}</dt>
          <dd className="mt-1 text-3xl font-bold">{card.value}</dd>
        </div>
      ))}
    </dl>
  );
}
