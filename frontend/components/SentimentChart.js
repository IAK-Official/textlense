"use client";

import { Bar, BarChart, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { CHART, formatNumber, SENTIMENTS } from "@/lib/display";
import Card from "./Card";

export default function SentimentChart({ sentiment }) {
  const data = SENTIMENTS.map(({ key, label, color }) => ({
    label, color, count: sentiment[key].count, percent: `${sentiment[key].percent}%`,
  }));
  return (
    <Card title="Sentiment" note="How people feel. Each comment is scored by its words.">
      <ResponsiveContainer width="100%" height={180}>
        <BarChart data={data} layout="vertical" margin={{ left: 0, right: 56, top: 0, bottom: 0 }}>
          <XAxis type="number" hide />
          <YAxis type="category" dataKey="label" width={72} axisLine={false} tickLine={false} tick={{ fill: CHART.text }} />
          <Tooltip cursor={{ fill: "#eaf7ff" }} formatter={(value) => [formatNumber(value), "Comments"]} />
          <Bar dataKey="count" barSize={24} radius={[0, 4, 4, 0]} isAnimationActive={false}>
            {data.map((item) => <Cell key={item.label} fill={item.color} />)}
            <LabelList dataKey="percent" position="right" fill="#12324a" fontWeight={600} />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </Card>
  );
}
