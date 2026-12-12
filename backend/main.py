"""The web API. This file only holds the routes; the real work happens in the other files."""

import json
import threading
import time
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel

import ai
import config
import loading
import report
import storage
from analysis import FLAG_TYPES, AnalysisError, run_analysis

SAMPLES = {
    "amazon_reviews": "Amazon product reviews (dates and ratings)",
    "airline_tweets": "Tweets to US airlines (one week)",
    "support_tickets": "Customer support tickets (synthetic)",
    "made_up_demo": "Made-up shop feedback with planted red flags (test data)",
}

# Only one analysis at a time, to protect the memory of a small server.
analysis_lock = threading.Lock()


def clean_up_every_hour():
    while True:
        storage.delete_old_files()
        time.sleep(3600)


@asynccontextmanager
async def lifespan(app):
    threading.Thread(target=clean_up_every_hour, daemon=True).start()
    yield


app = FastAPI(title="TextLens API", lifespan=lifespan)


# --- Turn our own errors into clear messages for the user ---

@app.exception_handler(storage.NotFoundError)
def handle_not_found(request: Request, error: storage.NotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(error)})


@app.exception_handler(loading.LoadError)
@app.exception_handler(AnalysisError)
def handle_bad_input(request: Request, error: Exception):
    return JSONResponse(status_code=400, content={"detail": str(error)})


# --- Datasets ---

def save_dataset(file_bytes, extension, file_name):
    """Check the file, store it, and describe it for the column picker."""
    table = loading.read_table(file_bytes, extension)
    dataset_id = storage.new_id()
    storage.build_path(dataset_id, extension).write_bytes(file_bytes)
    storage.save_json(dataset_id, ".dataset.json", {"file_name": file_name, "extension": extension})
    return {
        "dataset_id": dataset_id,
        "file_name": file_name,
        "row_count": len(table),
        "columns": list(table.columns),
        "preview": table.head(config.PREVIEW_ROWS).fillna("").to_dict(orient="records"),
        "suggested": loading.suggest_columns(table),
    }


@app.get("/api/health")
def health():
    return {"status": "ok", "ai_enabled": bool(config.GEMINI_API_KEY)}


@app.get("/api/samples")
def list_samples():
    return [
        {"name": name, "description": description}
        for name, description in SAMPLES.items()
        if (config.SAMPLES_FOLDER / f"{name}.csv").exists()
    ]


@app.post("/api/datasets")
def upload_dataset(file: UploadFile = File(...)):
    file_name = Path(file.filename or "file").name
    extension = Path(file_name).suffix.lower()
    if extension not in config.ALLOWED_EXTENSIONS:
        raise HTTPException(400, "Please upload a .csv or .xlsx file.")
    max_bytes = config.MAX_FILE_MB * 1024 * 1024
    file_bytes = file.file.read(max_bytes + 1)
    if len(file_bytes) > max_bytes:
        raise HTTPException(413, f"The file is larger than {config.MAX_FILE_MB} MB.")
    return save_dataset(file_bytes, extension, file_name)


@app.post("/api/datasets/sample/{name}")
def load_sample(name: str):
    path = config.SAMPLES_FOLDER / f"{name}.csv"
    if name not in SAMPLES or not path.exists():
        raise HTTPException(404, "This sample does not exist.")
    return save_dataset(path.read_bytes(), ".csv", path.name)


# --- Analysis ---

class AnalyzeRequest(BaseModel):
    dataset_id: str
    text_col: str
    date_col: str | None = None
    rating_col: str | None = None


@app.post("/api/analyze")
def analyze(request: AnalyzeRequest):
    dataset = storage.load_json(request.dataset_id, ".dataset.json")
    if not analysis_lock.acquire(blocking=False):
        raise HTTPException(429, "Another analysis is running. Please try again in a moment.")
    try:
        path = storage.find_path(request.dataset_id, dataset["extension"])
        table = loading.read_table(path.read_bytes(), dataset["extension"])
        for column in [request.text_col, request.date_col, request.rating_col]:
            if column and column not in table.columns:
                raise HTTPException(400, f'The column "{column}" does not exist.')

        result, comments, export = run_analysis(
            table, request.text_col, request.date_col or None, request.rating_col or None
        )
        analysis_id = storage.new_id()
        result["analysis_id"] = analysis_id
        result["file_name"] = dataset["file_name"]
        result["created"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        # utf-8-sig helps Excel to show special characters correctly.
        export.to_csv(storage.build_path(analysis_id, ".export.csv"), index=False, encoding="utf-8-sig")
        storage.save_json(analysis_id, ".comments.json", comments)
        storage.save_json(analysis_id, ".result.json", result)
        return result
    finally:
        analysis_lock.release()


@app.get("/api/analysis/{analysis_id}")
def get_analysis(analysis_id: str):
    return storage.load_json(analysis_id, ".result.json")


@app.post("/api/summary/{analysis_id}")
def create_summary(analysis_id: str):
    result = storage.load_json(analysis_id, ".result.json")
    # An AI summary is kept; a template summary is retried, in case Gemini works now.
    if result["summary"] and (result["summary"]["made_by_ai"] or not config.GEMINI_API_KEY):
        return result["summary"]
    result["summary"] = ai.write_summary(result)
    storage.save_json(analysis_id, ".result.json", result)
    return result["summary"]


@app.get("/api/comments/{analysis_id}")
def get_comments(
    analysis_id: str,
    topic: int | None = None,
    sentiment: str | None = None,
    flag: str | None = None,
    search: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    """Filter the comments. flag="any" returns every flagged comment."""
    if flag and flag not in FLAG_TYPES + ["any"]:
        raise HTTPException(400, "Unknown flag type.")
    matches = []
    for comment in storage.load_json(analysis_id, ".comments.json"):
        flag_types = [item["type"] for item in comment["flags"]]
        if topic is not None and comment["topic_id"] != topic:
            continue
        if sentiment and comment["sentiment"] != sentiment:
            continue
        if flag == "any" and not flag_types:
            continue
        if flag and flag != "any" and flag not in flag_types:
            continue
        if search and search.lower() not in comment["text"].lower():
            continue
        matches.append(comment)
    start = (page - 1) * page_size
    return {"total": len(matches), "page": page, "page_size": page_size,
            "comments": matches[start:start + page_size]}


# --- Downloads and evaluation ---

@app.get("/api/export/{analysis_id}")
def export_csv(analysis_id: str):
    path = storage.find_path(analysis_id, ".export.csv")
    return FileResponse(path, media_type="text/csv", filename="textlens_export.csv")


@app.get("/api/report/{analysis_id}")
def html_report(analysis_id: str):
    page = report.build_report(storage.load_json(analysis_id, ".result.json"))
    return HTMLResponse(page, headers={
        "Content-Disposition": 'attachment; filename="textlens_report.html"'
    })


@app.get("/api/evaluation")
def get_evaluation():
    """Accuracy figures written by the scripts in the training folder."""
    result = {}
    for name in ["sentiment", "toxicity"]:
        path = config.MODELS_FOLDER / f"{name}_metrics.json"
        result[name] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    return result
