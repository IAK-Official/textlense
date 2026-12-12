"use client";

import { useEffect, useState } from "react";
import Card from "@/components/Card";
import DataTable from "@/components/DataTable";
import ErrorMessage from "@/components/ErrorMessage";
import { getEvaluation } from "@/lib/api";
import { formatNumber } from "@/lib/display";

function percent(value) {
  return `${(value * 100).toFixed(1)}%`;
}

function ConfusionMatrix({ title, labels, matrix }) {
  return (
    <div>
      <h3 className="mb-2 font-semibold">{title}</h3>
      <DataTable
        headers={["True label", ...labels.map((label) => `Predicted ${label}`)]}
        rows={matrix.map((row, index) => [labels[index], ...row.map(formatNumber)])}
      />
    </div>
  );
}

function SentimentResults({ metrics }) {
  const { vader, trained_model, baseline } = metrics;
  return (
    <div className="space-y-6">
      <DataTable
        headers={["Method", "Accuracy", "Macro F1"]}
        rows={[
          ["VADER (used in this app)", percent(vader.accuracy), percent(vader.macro_f1)],
          ["Our own model, trained on airline tweets", percent(trained_model.accuracy), percent(trained_model.macro_f1)],
          [`Always guessing “${baseline.label}”`, percent(baseline.accuracy), "–"],
        ]}
      />
      <div className="max-w-prose space-y-2">
        <p>
          VADER scores words from a fixed list and has never seen these tweets. It does worse than always
          guessing “negative”, because most of these tweets are complaints and polite words mislead it:
          “help”, “please” and “better” count as positive, even in a complaint.
        </p>
        <p>
          The trained model is better here because it learned from {formatNumber(metrics.train_rows)} similar
          tweets. It is not used in the app, because it has only learned how people write about airlines,
          and TextLens must work for any topic.
        </p>
        <p><b>Macro F1</b> is the average quality over the three labels, so rare labels count as much as common ones.</p>
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <ConfusionMatrix title="VADER" labels={metrics.labels} matrix={vader.confusion_matrix} />
        <ConfusionMatrix title="Our own model" labels={metrics.labels} matrix={trained_model.confusion_matrix} />
      </div>
    </div>
  );
}

function ToxicityResults({ metrics }) {
  const rows = [metrics.at_app_threshold, metrics.at_default_threshold].map((result, index) => [
    `${percent(result.threshold)}${index === 0 ? " (used in this app)" : ""}`,
    percent(result.precision), percent(result.recall), percent(result.f1),
  ]);
  return (
    <div className="space-y-4">
      <DataTable headers={["Flag when the score is at least", "Precision", "Recall", "F1"]} rows={rows} />
      <div className="max-w-prose space-y-2">
        <p><b>ROC-AUC:</b> {metrics.roc_auc.toFixed(3)} (1.0 is perfect, 0.5 is guessing).</p>
        <p>
          <b>Precision</b>: how many flagged comments are really abusive. <b>Recall</b>: how many abusive
          comments are found. Accuracy is not shown, because only {percent(metrics.toxic_share)} of the
          comments are abusive: a model that never flags anything would still look accurate.
        </p>
        <p>
          The app uses the stricter limit, because wrongly accusing a normal comment is worse than missing
          an abusive one.
        </p>
        <p>
          The model learned from Wikipedia comments, so it is weaker on reviews. It can flag harsh but fair
          criticism (“this phone sucks”), and it scores some harmless sentences that mention identity too
          high, because such words often appear in abusive training comments.
        </p>
      </div>
    </div>
  );
}

export default function EvaluationPage() {
  const [metrics, setMetrics] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getEvaluation().then(setMetrics).catch((problem) => setError(problem.message));
  }, []);

  return (
    <div className="space-y-6 pt-6">
      <div className="max-w-2xl">
        <h1 className="text-4xl font-extrabold">How accurate is it?</h1>
        <p className="mt-3 text-lg">We tested the models on comments that people had labelled by hand.</p>
      </div>
      {error && <ErrorMessage>{error}</ErrorMessage>}
      {metrics && (
        <>
          <Card title="Sentiment" note={metrics.sentiment && `${metrics.sentiment.dataset}, ${formatNumber(metrics.sentiment.test_rows)} test tweets`}>
            {metrics.sentiment ? <SentimentResults metrics={metrics.sentiment} /> : <p>Not measured yet.</p>}
          </Card>
          <Card title="Abusive language" note={metrics.toxicity && `${metrics.toxicity.dataset}, ${formatNumber(metrics.toxicity.test_rows)} test comments`}>
            {metrics.toxicity ? <ToxicityResults metrics={metrics.toxicity} /> : (
              <p>The model is not trained yet. Until then, only a small list of abusive words is used.</p>
            )}
          </Card>
          <Card title="Limits to keep in mind">
            <ul className="max-w-prose list-disc space-y-1 pl-5">
              <li>Sarcasm, Roman Urdu and mixed languages are harder to score.</li>
              <li>Topics are groups of similar words. Some groups overlap.</li>
              <li>Red flags are risk signals, not proof.</li>
            </ul>
          </Card>
        </>
      )}
    </div>
  );
}
