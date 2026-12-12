"use client";

import { useEffect, useState } from "react";
import { getSamples } from "@/lib/api";

// Step 1: choose a file or a sample dataset.
export default function UploadStep({ busy, onFile, onSample }) {
  const [samples, setSamples] = useState([]);
  const [dragging, setDragging] = useState(false);

  useEffect(() => {
    // Without samples the upload still works, so a failure is not shown here.
    getSamples().then(setSamples).catch(() => {});
  }, []);

  function handleDrop(event) {
    event.preventDefault();
    setDragging(false);
    const file = event.dataTransfer.files[0];
    if (file && !busy) onFile(file);
  }

  return (
    <div className="grid gap-6 md:grid-cols-2">
      <label
        onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        className={`flex min-h-64 cursor-pointer flex-col items-center justify-center rounded-3xl border-2 border-dashed p-8 text-center focus-within:outline-3 focus-within:outline-ocean ${
          dragging ? "border-sun-deep bg-yellow-50" : "border-sky-400 bg-white"
        }`}
      >
        <span className="text-lg font-bold">{busy ? "Reading the file…" : "Drop your file here"}</span>
        <span className="mt-1 mb-5 text-sm text-soft">CSV or Excel (.xlsx), up to 20 MB</span>
        <span className="button-main">Choose a file</span>
        <input
          type="file"
          accept=".csv,.xlsx"
          disabled={busy}
          className="sr-only"
          onChange={(event) => {
            const file = event.target.files[0];
            event.target.value = ""; // so the same file can be chosen again
            if (file) onFile(file);
          }}
        />
      </label>

      <div className="rounded-3xl border border-line bg-white p-6">
        <h2 className="text-lg font-bold">Or try a sample</h2>
        <ul className="mt-3 space-y-2">
          {samples.map((sample) => (
            <li key={sample.name}>
              <button
                disabled={busy}
                onClick={() => onSample(sample.name)}
                className="w-full cursor-pointer rounded-2xl bg-sky-wash px-4 py-3 text-left font-semibold hover:bg-sky-100 disabled:opacity-50"
              >
                {sample.description}
              </button>
            </li>
          ))}
          {samples.length === 0 && <li className="text-soft">No samples available.</li>}
        </ul>
      </div>
    </div>
  );
}
