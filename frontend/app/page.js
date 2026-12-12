"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import ColumnPicker from "@/components/ColumnPicker";
import ErrorMessage from "@/components/ErrorMessage";
import UploadStep from "@/components/UploadStep";
import { analyze, loadSample, uploadFile } from "@/lib/api";

// Start page: upload a file, choose the columns, start the analysis.
export default function HomePage() {
  const router = useRouter();
  const [dataset, setDataset] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  // Runs a backend call and takes care of the busy state and errors.
  async function run(action) {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (problem) {
      setError(problem.message);
    }
    setBusy(false);
  }

  async function startAnalysis(columns) {
    const result = await analyze({ dataset_id: dataset.dataset_id, ...columns });
    router.push(`/analysis/${result.analysis_id}`);
  }

  return (
    <div className="space-y-8 pt-6">
      <div className="max-w-2xl">
        <h1 className="text-4xl font-extrabold tracking-tight md:text-5xl">
          See what thousands of comments are saying
        </h1>
        <p className="mt-4 text-lg">
          Upload reviews, survey answers or support tickets. TextLens finds the mood, the main
          topics and suspicious comments.
        </p>
      </div>

      {error && <ErrorMessage>{error}</ErrorMessage>}

      {dataset ? (
        <ColumnPicker
          key={dataset.dataset_id}
          dataset={dataset}
          busy={busy}
          onAnalyze={(columns) => run(() => startAnalysis(columns))}
          onBack={() => { setDataset(null); setError(""); }}
        />
      ) : (
        <UploadStep
          busy={busy}
          onFile={(file) => run(async () => setDataset(await uploadFile(file)))}
          onSample={(name) => run(async () => setDataset(await loadSample(name)))}
        />
      )}
    </div>
  );
}
