"""Tests for the analysis engine."""

import io

import numpy as np
import pandas as pd
import pytest

import ai
import cleaning
import config
import flags
import loading
import trends
from analysis import AnalysisError, run_analysis


@pytest.fixture(scope="module")
def demo():
    table = loading.read_table((config.SAMPLES_FOLDER / "made_up_demo.csv").read_bytes(), ".csv")
    return run_analysis(table, "feedback", "date", "rating")


# --- Loading ---

@pytest.mark.parametrize("separator", [",", ";", "\t", "|"])
def test_detects_separator(separator):
    text = f'text{separator}stars\n"nice, really; good"{separator}5\n'
    table = loading.read_table(text.encode(), ".csv")
    assert list(table.columns) == ["text", "stars"]
    assert table.iloc[0]["text"] == "nice, really; good"


def test_reads_latin1_and_excel():
    assert loading.read_table("text\ncaf\xe9 ok".encode("latin-1"), ".csv").iloc[0, 0] == "café ok"
    buffer = io.BytesIO()
    pd.DataFrame({"text": ["hello"], "n": [1]}).to_excel(buffer, index=False)
    assert loading.read_table(buffer.getvalue(), ".xlsx").iloc[0]["text"] == "hello"


@pytest.mark.parametrize("content, extension", [(b"", ".csv"), (b"only_header\n", ".csv"), (b"junk", ".xlsx")])
def test_bad_files_give_a_clear_error(content, extension):
    with pytest.raises(loading.LoadError):
        loading.read_table(content, extension)


def test_day_first_dates_and_numbers():
    dates = loading.parse_dates(pd.Series(["05/01/2026", "25/01/2026", "5", "nonsense", None]))
    assert dates[0].month == 1 and dates[1].day == 25
    assert dates[2:].isna().all()


# --- Cleaning ---

def test_cleaning():
    assert cleaning.clean_text("@shop  GREAT!!! see https://x.co &amp; more") == "great! see & more"
    assert not cleaning.is_usable("👍👍👍")
    assert not cleaning.is_usable("ok")
    assert cleaning.is_usable("بہت اچھا ہے")
    assert cleaning.looks_non_english("delivery bohat late thi aur packing kharab")
    assert not cleaning.looks_non_english("the delivery was very late and the box was damaged")


# --- Flags ---

def test_duplicates_ignore_short_comments():
    texts = ["good product"] * 5 + ["this shop has the best shoes ever"] * 2 + ["something else entirely was written here"]
    assert set(flags.find_exact_duplicates(texts, list(range(1, 9)))) == {5, 6}
    assert flags.count_generic_comments(texts)["total"] == 5


def test_near_duplicates_work_across_chunks(monkeypatch):
    monkeypatch.setattr(config, "SIMILARITY_CHUNK_ROWS", 2)
    base = "amazing shop with quality products and super fast delivery that everyone will enjoy a lot"
    texts = [base, "the battery of my phone died after one day", "support never answered any of my emails", base + " today"]
    found = flags.find_near_duplicates(texts, [1, 2, 3, 4])
    assert set(found) == {0, 3}
    assert "#4" in found[0] and "#1" in found[3]


def test_toxicity_model_ignores_very_short_comments():
    model = flags.load_toxicity_model()
    assert model is not None
    found = flags.find_abusive(["like", "you are a stupid person", "the delivery was on time"], model)
    assert set(found) == {1}


def test_planted_problems_are_found(demo):
    result, _, _ = demo
    counts = result["flags"]["counts"]
    assert counts["exact_duplicate"] == 30
    assert counts["near_duplicate"] >= 10
    assert counts["abusive"] >= 2
    assert [burst["date"] for burst in result["flags"]["bursts"]] == ["2026-02-14"]


# --- Trends and comparison ---

def test_period_depends_on_date_range():
    def period(end):
        return trends.choose_period(pd.to_datetime(pd.Series(["2026-01-01", end])))
    assert [period("2026-02-01"), period("2026-08-01"), period("2027-08-01")] == ["day", "week", "month"]


def test_quiet_periods_have_no_percentage():
    dates = pd.Series(pd.to_datetime(["2026-01-01"] * 6 + ["2026-01-03"], utc=True))
    result = trends.build_trends(dates, np.array(["negative"] * 7), np.array([0] * 7))
    assert [(p["count"], p["negative_percent"]) for p in result["points"]] == [(6, 100.0), (0, None), (1, None)]


def test_group_splitting():
    stars = trends.split_into_groups(pd.Series(["1", "2", "3", "4", "5"]))
    assert [int(mask.sum()) for _, mask in stars] == [2, 2]
    out_of_100 = trends.split_into_groups(pd.Series([str(n) for n in range(0, 101)]))
    assert out_of_100[0][0].startswith("Lowest")
    cities = trends.split_into_groups(pd.Series(["Lahore"] * 3 + ["Karachi"] * 2 + ["Multan", None]))
    assert [name for name, _ in cities] == ["Lahore", "Karachi"]
    assert trends.split_into_groups(pd.Series(["same"] * 5)) is None


# --- Whole analysis ---

def test_results_fit_together(demo):
    result, comments, export = demo
    assert sum(item["count"] for item in result["overview"]["sentiment"].values()) == len(comments)
    assert sum(topic["size"] for topic in result["topics"]) <= len(comments)
    assert len(export) == 419 and export["textlens_sentiment"].notna().sum() == len(comments)
    for comment in comments[:50]:  # every result must sit next to the right original row
        assert export.loc[comment["row"] - 1, "feedback"] == comment["text"]


def test_small_file_shows_only_sentiment():
    result, comments, _ = run_analysis(pd.DataFrame({"t": ["I love it", "I hate it", None]}), "t")
    assert [c["sentiment"] for c in comments] == ["positive", "negative"]
    assert result["topics"] == [] and "only sentiment" in " ".join(result["notices"])


def test_difficult_files_do_not_crash():
    run_analysis(pd.DataFrame({"t": ["the same text again and again"] * 60}), "t")
    run_analysis(pd.DataFrame({"t": ["and the of"] * 60, "d": ["x"] * 60, "r": [None] * 60}), "t", "d", "r")
    with pytest.raises(AnalysisError):
        run_analysis(pd.DataFrame({"t": ["👍", None]}), "t")


def test_large_file_is_sampled(monkeypatch):
    monkeypatch.setattr(config, "MAX_ROWS", 100)
    table = pd.DataFrame({"t": [f"comment number {n} about delivery" for n in range(300)]})
    result, comments, _ = run_analysis(table, "t")
    assert len(comments) == 100 and "random sample" in result["notices"][0]


# --- AI ---

def test_gemini_failure_uses_fallback(demo, monkeypatch):
    def broken(prompt):
        raise TimeoutError
    monkeypatch.setattr(config, "GEMINI_API_KEY", "fake")
    monkeypatch.setattr(ai, "ask_gemini", broken)
    assert ai.write_summary(demo[0])["made_by_ai"] is False
    assert ai.name_topics(demo[0]["topics"])[1] is False


def test_gemini_gets_at_most_ten_comments(demo, monkeypatch):
    prompts = []

    def fake(prompt):
        prompts.append(prompt)
        return {"summary": "Fine.", "actions": ["Act."], "names": ["Name"] * len(demo[0]["topics"])}
    monkeypatch.setattr(config, "GEMINI_API_KEY", "fake")
    monkeypatch.setattr(ai, "ask_gemini", fake)
    assert ai.write_summary(demo[0])["made_by_ai"] is True
    assert ai.name_topics(demo[0]["topics"])[1] is True
    sent = {c["text"] for c in demo[1] if any(c["text"] in prompt for prompt in prompts) and len(c["text"].split()) >= 5}
    assert len(sent) <= 10
    assert all(prompt.count('"sample_comment"') <= 10 for prompt in prompts)


def test_personal_details_are_hidden():
    hidden = ai.hide_personal_details("Mail ali@example.com or call 0300-1234567")
    assert "ali@" not in hidden and "1234567" not in hidden
