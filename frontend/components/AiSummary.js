"use client";

import { useEffect, useRef, useState } from "react";
import { createSummary } from "@/lib/api";
import Card from "./Card";
import ErrorMessage from "./ErrorMessage";

export default function AiSummary({ analysis_id, savedSummary }) {
  const [summary, setSummary] = useState(savedSummary);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const started = useRef(false);

  async function load() {
    setBusy(true);
    setError("");
    try {
      setSummary(await createSummary(analysis_id));
    } catch (problem) {
      setError(problem.message);
    }
    setBusy(false);
  }

  useEffect(() => {
    // React runs effects twice in development; "started" prevents a second AI call.
    if (savedSummary || started.current) return;
    started.current = true;
    load();
  });

  const retryButton = !summary?.made_by_ai && (
    <button className="button-light" disabled={busy} onClick={load}>
      {busy ? "Writing…" : "Try again with AI"}
    </button>
  );

  return (
    <Card
      title="Summary"
      note={summary && (summary.made_by_ai ? "Written by Google Gemini from the results below. AI can make mistakes." : "Built from the numbers, because AI is switched off or not available.")}
      action={retryButton}
    >
      {error && <ErrorMessage>{error}</ErrorMessage>}
      {!summary && !error && <p role="status" className="text-soft">Writing the summary…</p>}
      {summary && (
        <div className="grid gap-6 md:grid-cols-[3fr_2fr]">
          <p className="max-w-prose leading-relaxed">{summary.text}</p>
          <div className="rounded-2xl bg-yellow-50 p-4">
            <h3 className="font-bold">Suggested actions</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5">
              {summary.actions.map((action) => <li key={action}>{action}</li>)}
            </ul>
          </div>
        </div>
      )}
    </Card>
  );
}
