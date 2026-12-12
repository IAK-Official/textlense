// Shared names and colours, so the same thing looks the same everywhere.

export const SENTIMENTS = [
  { key: "positive", label: "Positive", color: "#0284c7" },
  { key: "neutral", label: "Neutral", color: "#94a3b8" },
  { key: "negative", label: "Negative", color: "#f2553d" },
];

export const GROUP_COLORS = ["#e08a00", "#8b5cf6"];

export const CHART = { main: "#0284c7", negative: "#f2553d", grid: "#d6e8f5", text: "#4b6b82" };

export const FLAGS = {
  exact_duplicate: { label: "Exact duplicates", help: "The same text of 5 or more words appears more than once." },
  near_duplicate: { label: "Near-duplicates", help: "Almost the same text as another comment (90% or more similar)." },
  abusive: { label: "Abusive comments", help: "Insulting or offensive language." },
  burst: { label: "Suspicious bursts", help: "Copied comments on a day with unusually many comments." },
};

export function formatNumber(value) {
  return value.toLocaleString("en-US");
}
