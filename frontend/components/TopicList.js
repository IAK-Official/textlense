"use client";

import { useState } from "react";
import { formatNumber } from "@/lib/display";
import Card from "./Card";
import SentimentBar, { SentimentLegend } from "./SentimentBar";

export default function TopicList({ topics, madeByAi, onShowComments }) {
  const [openTopic, setOpenTopic] = useState(null);
  if (topics.length === 0) return null;

  return (
    <Card
      title="Topics"
      note={`Comments with similar words are grouped together. ${madeByAi ? "The names were written by Google Gemini." : "The names are the most typical words of each group."} Click a topic to read examples.`}
      action={<SentimentLegend />}
    >
      <ul className="divide-y divide-line">
        {topics.map((topic) => {
          const isOpen = openTopic === topic.id;
          return (
            <li key={topic.id}>
              <button
                aria-expanded={isOpen}
                onClick={() => setOpenTopic(isOpen ? null : topic.id)}
                className="grid w-full cursor-pointer gap-x-6 gap-y-2 rounded-xl px-2 py-3 text-left hover:bg-sky-wash md:grid-cols-[2fr_1fr_1.5fr] md:items-center"
              >
                <span>
                  <span className="block font-bold">{topic.name}</span>
                  <span className="block text-sm text-soft">{topic.keywords.join(" · ")}</span>
                </span>
                <span className="text-sm tabular-nums">
                  {formatNumber(topic.size)} comments ({topic.percent}%)
                </span>
                <span>
                  <SentimentBar sentiment={topic.sentiment} />
                  <span className="mt-1 block text-sm text-soft">{topic.sentiment.negative.percent}% negative</span>
                </span>
              </button>
              {isOpen && (
                <div className="space-y-2 px-2 pb-5">
                  {topic.samples.map((sample, index) => (
                    <p key={index} className="max-w-4xl rounded-2xl bg-sky-wash px-4 py-2 break-words">
                      {sample.slice(0, 400)}
                    </p>
                  ))}
                  <button className="button-light" onClick={() => onShowComments({ topic: String(topic.id) })}>
                    Show all comments in this topic
                  </button>
                </div>
              )}
            </li>
          );
        })}
      </ul>
    </Card>
  );
}
