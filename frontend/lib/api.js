// ALL calls to the backend are in this file.

async function request(path, options) {
  let response;
  try {
    response = await fetch(`/api${path}`, options);
  } catch {
    throw new Error("The server cannot be reached. Is the backend running?");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const hasMessage = typeof data?.detail === "string";
    throw new Error(hasMessage ? data.detail : "Something went wrong. Is the backend running?");
  }
  return data;
}

export function getSamples() {
  return request("/samples");
}

const MAX_FILE_MB = 20; // same limit as in backend/config.py

export async function uploadFile(file) {
  if (file.size > MAX_FILE_MB * 1024 * 1024) {
    throw new Error(`The file is larger than ${MAX_FILE_MB} MB.`);
  }
  const form = new FormData();
  form.append("file", file);
  return request("/datasets", { method: "POST", body: form });
}

export function loadSample(name) {
  return request(`/datasets/sample/${name}`, { method: "POST" });
}

export function analyze({ dataset_id, text_col, date_col, rating_col }) {
  return request("/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      dataset_id,
      text_col,
      date_col: date_col || null,
      rating_col: rating_col || null,
    }),
  });
}

export function getAnalysis(analysis_id) {
  return request(`/analysis/${analysis_id}`);
}

export function createSummary(analysis_id) {
  return request(`/summary/${analysis_id}`, { method: "POST" });
}

export function getComments(analysis_id, filters) {
  // Leave out empty filters. Topic 0 is a real topic, so only skip "" and null.
  const filled = Object.entries(filters).filter(([, value]) => value !== "" && value != null);
  return request(`/comments/${analysis_id}?${new URLSearchParams(filled)}`);
}

export function getEvaluation() {
  return request("/evaluation");
}

export function exportUrl(analysis_id) {
  return `/api/export/${analysis_id}`;
}

export function reportUrl(analysis_id) {
  return `/api/report/${analysis_id}`;
}
