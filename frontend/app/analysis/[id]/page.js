"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import AiSummary from "@/components/AiSummary";
import CommentExplorer from "@/components/CommentExplorer";
import ErrorMessage from "@/components/ErrorMessage";
import OverviewCards from "@/components/OverviewCards";
import RatingComparison from "@/components/RatingComparison";
import RedFlags from "@/components/RedFlags";
import SentimentChart from "@/components/SentimentChart";
import TopicList from "@/components/TopicList";
import TrendCharts from "@/components/TrendCharts";
import { exportUrl, getAnalysis, reportUrl } from "@/lib/api";

// The dashboard. It loads the saved results, so refreshing the page works.
export default function AnalysisPage() {
  const { id } = useParams();
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [explorer, setExplorer] = useState({ filters: {}, version: 0 });

  useEffect(() => {
    getAnalysis(id).then(setResult).catch((problem) => setError(problem.message));
  }, [id]);

  // Other sections use this to open the comment list with a filter.
  function showComments(filters) {
    // A new version number makes React start the explorer again with these filters.
    setExplorer({ filters, version: explorer.version + 1 });
    document.getElementById("comments").scrollIntoView({ behavior: "smooth" });
  }

  if (error) {
    return (
      <div className="space-y-4 pt-6">
        <ErrorMessage>{error}</ErrorMessage>
        <Link href="/" className="button-main">Start a new analysis</Link>
      </div>
    );
  }
  if (!result) return <p role="status" className="pt-6">Loading the results…</p>;

  const enoughForFlags = result.topics.length > 0 || result.flags.counts.any > 0;
  return (
    <div className="space-y-6 pt-2">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold break-all">{result.file_name}</h1>
          <p>Column “{result.columns.text_col}”, analysed {result.created}</p>
        </div>
        <div className="flex gap-3">
          <a className="button-main" href={exportUrl(id)}>Download CSV</a>
          <a className="button-light" href={reportUrl(id)}>Download report</a>
        </div>
      </div>

      {result.notices.length > 0 && (
        <ul className="list-disc space-y-1 rounded-2xl border border-yellow-300 bg-yellow-50 py-3 pr-4 pl-8 text-sm">
          {result.notices.map((notice) => <li key={notice}>{notice}</li>)}
        </ul>
      )}

      <OverviewCards overview={result.overview} />
      <AiSummary analysis_id={id} savedSummary={result.summary} />
      <SentimentChart sentiment={result.overview.sentiment} />
      <TopicList topics={result.topics} madeByAi={result.topic_names_made_by_ai} onShowComments={showComments} />
      {enoughForFlags && <RedFlags flags={result.flags} onShowComments={showComments} />}
      <TrendCharts trends={result.trends} topics={result.topics} />
      <RatingComparison comparison={result.comparison} topics={result.topics} column={result.columns.rating_col} />
      <CommentExplorer key={explorer.version} analysis_id={id} topics={result.topics} startFilters={explorer.filters} />
    </div>
  );
}
