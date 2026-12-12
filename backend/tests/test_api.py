"""Tests for the web API, from upload to download."""

import os
import time

import pytest
from fastapi.testclient import TestClient

import config
import main
import storage

client = TestClient(main.app)


@pytest.fixture
def analysis_id():
    dataset = client.post("/api/datasets/sample/made_up_demo").json()
    assert dataset["suggested"] == {"text_col": "feedback", "date_col": "date", "rating_col": "rating"}
    response = client.post("/api/analyze", json={"dataset_id": dataset["dataset_id"], **dataset["suggested"]})
    assert response.status_code == 200
    return response.json()["analysis_id"]


def test_full_journey(analysis_id):
    assert client.get(f"/api/analysis/{analysis_id}").json()["overview"]["total_comments"] == 416
    assert client.post(f"/api/summary/{analysis_id}").json()["text"]

    flagged = client.get(f"/api/comments/{analysis_id}", params={"flag": "any", "page_size": 5}).json()
    assert len(flagged["comments"]) == 5 and all(c["flags"] for c in flagged["comments"])
    found = client.get(f"/api/comments/{analysis_id}", params={"search": "SCUMBAGS"}).json()
    assert found["total"] == 1
    assert client.get(f"/api/comments/{analysis_id}", params={"flag": "wrong"}).status_code == 400

    assert "textlens_sentiment" in client.get(f"/api/export/{analysis_id}").text
    assert "<h2>Topics</h2>" in client.get(f"/api/report/{analysis_id}").text


def test_report_escapes_html():
    rows = "\n".join(f'"<script>alert({n})</script> you idiot, order {n} is late again"' for n in range(60))
    dataset = client.post("/api/datasets", files={"file": ("<b>x.csv", f"text\n{rows}")}).json()
    result = client.post("/api/analyze", json={"dataset_id": dataset["dataset_id"], "text_col": "text"}).json()
    assert "<script>" not in client.get(f"/api/report/{result['analysis_id']}").text


def test_upload_limits(monkeypatch):
    assert client.post("/api/datasets", files={"file": ("x.exe", b"abc")}).status_code == 400
    assert client.post("/api/datasets", files={"file": ("x.csv", b"")}).status_code == 400
    monkeypatch.setattr(config, "MAX_FILE_MB", 0)
    assert client.post("/api/datasets", files={"file": ("x.csv", b"a,b\n1,2")}).status_code == 413


def test_bad_ids_and_columns():
    assert client.get("/api/analysis/not-a-uuid").status_code == 404
    assert client.get("/api/export/..%2F..%2Fmain.py").status_code == 404
    assert client.get(f"/api/analysis/{storage.new_id()}").status_code == 404
    dataset = client.post("/api/datasets/sample/made_up_demo").json()
    request = {"dataset_id": dataset["dataset_id"], "text_col": "wrong"}
    assert client.post("/api/analyze", json=request).status_code == 400
    assert not main.analysis_lock.locked()


def test_only_one_analysis_at_a_time():
    dataset = client.post("/api/datasets/sample/made_up_demo").json()
    with main.analysis_lock:
        response = client.post("/api/analyze", json={"dataset_id": dataset["dataset_id"], "text_col": "feedback"})
    assert response.status_code == 429


def test_old_files_are_deleted():
    old, new = storage.new_id(), storage.new_id()
    for file_id in (old, new):
        storage.save_json(file_id, ".result.json", {})
    long_ago = time.time() - 25 * 3600
    os.utime(storage.build_path(old, ".result.json"), (long_ago, long_ago))
    storage.delete_old_files()
    assert not storage.build_path(old, ".result.json").exists()
    assert storage.build_path(new, ".result.json").exists()
