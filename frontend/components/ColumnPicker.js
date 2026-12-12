"use client";

import { useState } from "react";
import { formatNumber } from "@/lib/display";
import DataTable from "./DataTable";

const CHOICES = [
  { key: "text_col", label: "Text column", help: "The comments to analyse" },
  { key: "date_col", label: "Date column (optional)", help: "Shows trends over time" },
  { key: "rating_col", label: "Rating or category (optional)", help: "Compares two groups" },
];

// Step 2: choose the columns. The backend's suggestions are filled in already.
export default function ColumnPicker({ dataset, busy, onAnalyze, onBack }) {
  const [columns, setColumns] = useState(dataset.suggested);

  return (
    <div className="space-y-6 rounded-3xl border border-line bg-white p-6">
      <div>
        <h2 className="text-xl font-bold">Choose the columns</h2>
        <p className="text-soft">{dataset.file_name} · {formatNumber(dataset.row_count)} rows</p>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        {CHOICES.map(({ key, label, help }) => (
          <label key={key} className="block">
            <span className="font-semibold">{label}</span>
            <span className="mb-1 block text-sm text-soft">{help}</span>
            <select
              className="field"
              value={columns[key] || ""}
              onChange={(event) => setColumns({ ...columns, [key]: event.target.value })}
            >
              {key !== "text_col" && <option value="">None</option>}
              {dataset.columns.map((column) => <option key={column}>{column}</option>)}
            </select>
          </label>
        ))}
      </div>

      <div>
        <h3 className="mb-2 font-semibold">First rows of your file</h3>
        <DataTable
          headers={dataset.columns}
          rows={dataset.preview.map((row) => dataset.columns.map((column) => row[column].slice(0, 160)))}
        />
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <button className="button-main" disabled={busy} onClick={() => onAnalyze(columns)}>
          {busy ? "Analysing…" : "Analyse"}
        </button>
        <button className="button-light" disabled={busy} onClick={onBack}>Choose another file</button>
        {busy && <p role="status" className="text-sm text-soft">This can take up to a minute for large files.</p>}
      </div>
      <p className="text-sm text-soft">
        If AI is switched on, topic keywords, totals and at most 10 short sample comments are sent
        to Google Gemini. With a free Gemini key, Google may use them to improve its products. Your full
        file is never sent, and it is deleted after 24 hours.
      </p>
    </div>
  );
}
