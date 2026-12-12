"use client";

import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { CHART, formatNumber, GROUP_COLORS } from "@/lib/display";
import Card from "./Card";
import DataTable from "./DataTable";
import SentimentBar, { SentimentLegend } from "./SentimentBar";

export default function RatingComparison({ comparison, topics, column }) {
  if (!comparison) return null;
  const [first, second] = comparison;
  const data = topics.map((topic) => ({
    name: topic.name, first: first.topics[topic.id], second: second.topics[topic.id],
  }));

  return (
    <Card
      title={`${first.name} compared with ${second.name}`}
      note={`Groups come from the column “${column}”.`}
      action={<SentimentLegend />}
    >
      <div className="grid gap-4 md:grid-cols-2">
        {comparison.map((group, index) => (
          <div key={group.name} className="rounded-2xl border border-line p-4">
            <h3 className="flex items-center gap-2 font-bold">
              <span aria-hidden="true" className="size-3 rounded-sm" style={{ backgroundColor: GROUP_COLORS[index] }} />
              {group.name}
            </h3>
            <p className="mb-2 text-sm text-soft">
              {formatNumber(group.count)} comments, {group.sentiment.negative.percent}% negative
            </p>
            <SentimentBar sentiment={group.sentiment} />
            <p className="mt-3 text-sm"><b>Typical words:</b> {group.keywords.join(", ") || "none"}</p>
          </div>
        ))}
      </div>

      <h3 className="mt-6 mb-2 font-semibold">What each group talks about (% of its comments)</h3>
      <ResponsiveContainer width="100%" height={topics.length * 48 + 70}>
        <BarChart data={data} layout="vertical" barGap={2} margin={{ left: 0, right: 16, top: 0, bottom: 0 }}>
          <CartesianGrid stroke={CHART.grid} horizontal={false} />
          <XAxis type="number" unit="%" tick={{ fill: CHART.text, fontSize: 12 }} tickLine={false} axisLine={false} />
          <YAxis type="category" dataKey="name" width={150} interval={0} tick={{ fill: CHART.text, fontSize: 12 }} tickLine={false} axisLine={false} />
          <Tooltip cursor={{ fill: "#eaf7ff" }} formatter={(value) => `${value}%`} />
          <Legend verticalAlign="top" align="left" itemSorter={null} formatter={(name) => <span className="text-sm text-soft">{name}</span>} />
          <Bar dataKey="first" name={first.name} fill={GROUP_COLORS[0]} maxBarSize={14} radius={[0, 4, 4, 0]} isAnimationActive={false} />
          <Bar dataKey="second" name={second.name} fill={GROUP_COLORS[1]} maxBarSize={14} radius={[0, 4, 4, 0]} isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>
      <DataTable
        hiddenTitle="Show these numbers as a table"
        headers={["Topic", first.name, second.name]}
        rows={data.map((item) => [item.name, `${item.first}%`, `${item.second}%`])}
      />
    </Card>
  );
}
