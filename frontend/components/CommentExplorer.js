"use client";

import { useEffect, useState } from "react";
import { getComments } from "@/lib/api";
import { FLAGS, formatNumber, SENTIMENTS } from "@/lib/display";
import Card from "./Card";
import ErrorMessage from "./ErrorMessage";

const NO_FILTERS = { topic: "", sentiment: "", flag: "", search: "" };

// "startFilters" comes from other sections, e.g. "Show all comments in this topic".
export default function CommentExplorer({ analysis_id, topics, startFilters }) {
  const [filters, setFilters] = useState({ ...NO_FILTERS, ...startFilters });
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let outdated = false; // true when the filters changed before the answer arrived
    // Wait a moment while the user types, instead of asking for every letter.
    const timer = setTimeout(async () => {
      try {
        const answer = await getComments(analysis_id, { ...filters, page });
        if (!outdated) { setResult(answer); setError(""); }
      } catch (problem) {
        if (!outdated) setError(problem.message);
      }
    }, 250);
    return () => { outdated = true; clearTimeout(timer); };
  }, [analysis_id, filters, page]);

  function change(key, value) {
    setFilters({ ...filters, [key]: value });
    setPage(1);
  }

  const topicNames = Object.fromEntries(topics.map((topic) => [topic.id, topic.name]));
  const pageCount = result ? Math.max(1, Math.ceil(result.total / result.page_size)) : 1;

  return (
    <Card title="All comments" id="comments">
      <div className="grid gap-3 md:grid-cols-4">
        <input className="field" type="search" aria-label="Search" placeholder="Search in comments" value={filters.search} onChange={(event) => change("search", event.target.value)} />
        <select className="field" aria-label="Topic" value={filters.topic} onChange={(event) => change("topic", event.target.value)}>
          <option value="">All topics</option>
          {topics.map((topic) => <option key={topic.id} value={topic.id}>{topic.name}</option>)}
        </select>
        <select className="field" aria-label="Sentiment" value={filters.sentiment} onChange={(event) => change("sentiment", event.target.value)}>
          <option value="">All sentiments</option>
          {SENTIMENTS.map(({ key, label }) => <option key={key} value={key}>{label}</option>)}
        </select>
        <select className="field" aria-label="Red flag" value={filters.flag} onChange={(event) => change("flag", event.target.value)}>
          <option value="">With or without flags</option>
          <option value="any">Any red flag</option>
          {Object.entries(FLAGS).map(([key, flag]) => <option key={key} value={key}>{flag.label}</option>)}
        </select>
      </div>

      {error && <div className="mt-4"><ErrorMessage>{error}</ErrorMessage></div>}
      {!result && !error && <p role="status" className="mt-4 text-soft">Loading comments…</p>}
      {result && (
        <>
          <p aria-live="polite" className="mt-4 text-sm text-soft">{formatNumber(result.total)} comments</p>
          <ul className="divide-y divide-line">
            {result.comments.map((comment) => {
              const sentiment = SENTIMENTS.find(({ key }) => key === comment.sentiment);
              const details = [
                `#${comment.row}`, topicNames[comment.topic_id], comment.date,
                comment.rating && `Rating: ${comment.rating}`,
              ].filter(Boolean);
              return (
                <li key={comment.row} className="py-3">
                  <p className="max-w-4xl break-words whitespace-pre-line">{comment.text}</p>
                  <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-soft">
                    <span className="flex items-center gap-1.5 font-semibold text-ink">
                      <span aria-hidden="true" className="size-2.5 rounded-full" style={{ backgroundColor: sentiment.color }} />
                      {sentiment.label}
                    </span>
                    {details.map((detail) => <span key={detail}>{detail}</span>)}
                  </p>
                  {comment.flags.map((flag) => (
                    <p key={flag.type} className="mt-1 text-sm">
                      <span className="rounded-full bg-yellow-100 px-2 py-0.5 font-semibold">{FLAGS[flag.type].label}</span>{" "}
                      {flag.reason}
                    </p>
                  ))}
                </li>
              );
            })}
          </ul>
          {result.total > result.page_size && (
            <div className="mt-3 flex items-center gap-3">
              <button className="button-light" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
              <span className="text-sm">Page {page} of {formatNumber(pageCount)}</span>
              <button className="button-light" disabled={page >= pageCount} onClick={() => setPage(page + 1)}>Next</button>
            </div>
          )}
        </>
      )}
    </Card>
  );
}
