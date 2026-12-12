"use client";

import { useState } from "react";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { CHART, formatNumber } from "@/lib/display";
import Card from "./Card";
import DataTable from "./DataTable";

const AXIS = { tick: { fill: CHART.text, fontSize: 12 }, tickLine: false, axisLine: { stroke: CHART.grid } };

function showPercent(value) {
  return value === null ? "–" : `${value}%`;
}

// One line showing a percentage over time.
function PercentLine({ data, dataKey, name, color }) {
  return (
    <ResponsiveContainer width="100%" height={220}>
      <LineChart data={data} margin={{ left: 0, right: 12, top: 8, bottom: 0 }}>
        <CartesianGrid stroke={CHART.grid} vertical={false} />
        <XAxis dataKey="period" minTickGap={32} {...AXIS} />
        <YAxis unit="%" width={48} {...AXIS} axisLine={false} />
        <Tooltip
          formatter={(value, _name, item) => [`${value}% of ${formatNumber(item.payload.count)} comments`, name]}
        />
        <Line
          dataKey={dataKey}
          stroke={color}
          strokeWidth={2}
          dot={data.length <= 31 ? { r: 4, fill: color, stroke: "white", strokeWidth: 2 } : false}
          activeDot={{ r: 5 }}
          connectNulls
          isAnimationActive={false}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}

export default function TrendCharts({ trends, topics }) {
  const [topicId, setTopicId] = useState("0");
  if (!trends) return null;

  const topicName = topics.find((topic) => String(topic.id) === topicId)?.name;
  const data = trends.points.map((point) => ({
    period: point.period,
    count: point.count,
    negative: point.negative_percent,
    topic: point.negative_percent === null ? null : point.topics[topicId] || 0,
  }));

  return (
    <Card
      title="Trends over time"
      note={`Shown per ${trends.period}. Percentages are left out when a ${trends.period} has fewer than 5 comments.`}
    >
      <div className="grid gap-8 lg:grid-cols-2">
        <div>
          <h3 className="mb-2 font-semibold">Number of comments</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={data} margin={{ left: 0, right: 12, top: 8, bottom: 0 }}>
              <CartesianGrid stroke={CHART.grid} vertical={false} />
              <XAxis dataKey="period" minTickGap={32} {...AXIS} />
              <YAxis width={48} allowDecimals={false} {...AXIS} axisLine={false} />
              <Tooltip cursor={{ fill: "#eaf7ff" }} formatter={(value) => [formatNumber(value), "Comments"]} />
              <Bar dataKey="count" fill={CHART.main} maxBarSize={24} radius={[4, 4, 0, 0]} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div>
          <h3 className="mb-2 font-semibold">Share of negative comments</h3>
          <PercentLine data={data} dataKey="negative" name="Negative" color={CHART.negative} />
        </div>
      </div>

      {topics.length > 0 && (
        <div className="mt-8">
          <label className="mb-2 flex flex-wrap items-center gap-3 font-semibold">
            Share of comments about
            <select className="field max-w-sm" value={topicId} onChange={(event) => setTopicId(event.target.value)}>
              {topics.map((topic) => <option key={topic.id} value={topic.id}>{topic.name}</option>)}
            </select>
          </label>
          <PercentLine data={data} dataKey="topic" name={topicName} color={CHART.main} />
        </div>
      )}

      <DataTable
        hiddenTitle="Show these numbers as a table"
        headers={[trends.period, "Comments", "Negative", ...(topicName ? [topicName] : [])]}
        rows={data.filter((point) => point.count > 0).map((point) => [
          point.period, formatNumber(point.count), showPercent(point.negative), ...(topicName ? [showPercent(point.topic)] : []),
        ])}
      />
    </Card>
  );
}
