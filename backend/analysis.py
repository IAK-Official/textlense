"""Runs the whole analysis, step by step, and collects the results for the dashboard."""

import numpy as np
import pandas as pd

import ai
import cleaning
import config
import flags
import loading
import sentiment
import topics
import trends

FLAG_TYPES = ["exact_duplicate", "near_duplicate", "abusive", "burst"]


class AnalysisError(Exception):
    """The analysis cannot run. The message is shown to the user."""


def run_analysis(table, text_col, date_col=None, rating_col=None):
    """Return (result for the dashboard, list of comments, enriched table for export)."""
    notices = []  # messages for the user, e.g. "a sample was used"

    # Step 1: clean the text and leave out unusable comments
    table = sample_if_large(table, notices)
    data = keep_usable_rows(table, text_col, notices)
    texts = data[text_col].astype(str).tolist()
    cleaned = [cleaning.clean_text(text) for text in texts]
    row_numbers = [int(index) + 1 for index in data.index]  # 1 = first data row of the file
    add_language_notice(cleaned, notices)

    # Step 2: sentiment
    scores = sentiment.score_comments([cleaning.remove_noise(text) for text in texts])
    sentiments = np.array([sentiment.label_from_score(score) for score in scores])

    # Step 3: dates and ratings (both optional)
    dates = read_dates(data, date_col, notices)
    ratings = data[rating_col].reset_index(drop=True) if rating_col else None

    # Step 4: topics, comparison and red flags (they need enough comments)
    topic_ids = np.full(len(texts), topics.NO_TOPIC)
    topic_list, silhouette_scores, names_made_by_ai = [], [], False
    comparison = None
    flag_reasons = {flag_type: {} for flag_type in FLAG_TYPES}
    burst_events = []
    generic = {"total": 0, "examples": []}

    if len(texts) < config.MIN_COMMENTS_FOR_TOPICS:
        notices.append(
            f"Only {len(texts)} usable comments. Topics, flags and comparisons need at least "
            f"{config.MIN_COMMENTS_FOR_TOPICS}, so only sentiment is shown."
        )
    else:
        topic_result = topics.find_topics(cleaned)
        if topic_result is None:
            notices.append("No topics were found: the comments have too few words in common.")
        else:
            topic_ids = topic_result["labels"]
            silhouette_scores = topic_result["scores"]
            topic_list, names_made_by_ai = build_topic_list(topic_result, texts, sentiments)
            if ratings is not None:
                comparison = trends.compare_groups(ratings, sentiments, topic_result)
                if comparison is None:
                    notices.append(f'"{rating_col}" could not be split into two groups to compare.')

        flag_reasons, burst_events = find_all_flags(cleaned, row_numbers, dates, notices)
        generic = flags.count_generic_comments(cleaned)

    # Step 5: trends over time
    trend_result = None
    if dates is not None:
        trend_result = trends.build_trends(dates, sentiments, topic_ids)

    # Step 6: put everything together
    comments = build_comments(
        texts, row_numbers, scores, sentiments, topic_ids, flag_reasons, dates, ratings
    )
    flag_counts = {flag_type: len(flag_reasons[flag_type]) for flag_type in FLAG_TYPES}
    flag_counts["any"] = sum(1 for comment in comments if comment["flags"])
    result = {
        "columns": {"text_col": text_col, "date_col": date_col, "rating_col": rating_col},
        "notices": notices,
        "overview": {
            "total_comments": len(texts),
            "sentiment": sentiment.count_sentiments(sentiments),
            "topic_count": len(topic_list),
            "flagged_comments": flag_counts["any"],
        },
        "topics": topic_list,
        "topic_names_made_by_ai": names_made_by_ai,
        "silhouette_scores": silhouette_scores,
        "flags": {
            "counts": flag_counts,
            "bursts": burst_events,
            "generic_comments": generic,
            "examples": pick_flag_examples(comments),
        },
        "trends": trend_result,
        "comparison": comparison,
        "summary": None,  # written later, when the dashboard asks for it
    }
    return result, comments, build_export(table, comments, topic_list)


# --- Preparing the data ---

def sample_if_large(table, notices):
    sampled = loading.limit_rows(table)
    if len(sampled) < len(table):
        notices.append(
            f"The file has {len(table):,} rows. A random sample of {len(sampled):,} was analysed."
        )
    return sampled


def keep_usable_rows(table, text_col, notices):
    usable = table[text_col].fillna("").astype(str).map(cleaning.is_usable).astype(bool)
    data = table[usable]
    if data.empty:
        raise AnalysisError(f'The column "{text_col}" has no usable comments.')
    skipped = len(table) - len(data)
    if skipped:
        notices.append(f"{skipped:,} empty or very short comments were skipped.")
    return data


def add_language_notice(cleaned, notices):
    share = np.mean([cleaning.looks_non_english(text) for text in cleaned])
    if share >= config.NON_ENGLISH_NOTICE_SHARE:
        notices.append(
            f"About {share:.0%} of the comments do not look like English (e.g. Roman Urdu). "
            "Sentiment and abuse detection are less reliable for them."
        )


def read_dates(data, date_col, notices):
    if not date_col:
        return None
    dates = loading.parse_dates(data[date_col]).reset_index(drop=True)
    if dates.notna().mean() < config.MIN_VALID_DATE_SHARE:
        notices.append(f'Trends are not shown: most values in "{date_col}" are not dates.')
        return None
    missing = int(dates.isna().sum())
    if missing:
        notices.append(f"{missing:,} comments have no valid date and are left out of the trends.")
    return dates


# --- Building the results ---

def build_topic_list(topic_result, texts, sentiments):
    topic_list = []
    for topic in topic_result["topics"]:
        samples = pick_different_samples(topic["typical_rows"], texts)
        in_topic = topic_result["labels"] == topic["id"]
        topic_list.append({
            "id": topic["id"],
            "keywords": topic["keywords"],
            "size": topic["size"],
            "percent": round(100 * topic["size"] / len(texts), 1),
            "sentiment": sentiment.count_sentiments(sentiments[in_topic]),
            "samples": samples,
            "ai_sample": ai.hide_personal_details(samples[0]),
        })
    names, made_by_ai = ai.name_topics(topic_list)
    for topic, name in zip(topic_list, names):
        topic["name"] = name
    return topic_list, made_by_ai


def pick_different_samples(rows, texts):
    samples = []
    for row in rows:
        if texts[row] not in samples:
            samples.append(texts[row])
        if len(samples) == config.SAMPLES_PER_TOPIC:
            break
    return samples


def find_all_flags(cleaned, row_numbers, dates, notices):
    exact = flags.find_exact_duplicates(cleaned, row_numbers)
    near = flags.find_near_duplicates(cleaned, row_numbers)

    model = flags.load_toxicity_model()
    if model is None:
        notices.append(
            "The trained abuse model is not installed, so only a small list of abusive words is used."
        )
    abusive = flags.find_abusive(cleaned, model)

    burst_events, burst = [], {}
    if dates is not None:
        burst_events, burst = flags.find_bursts(dates, set(exact) | set(near))
    reasons = {"exact_duplicate": exact, "near_duplicate": near, "abusive": abusive, "burst": burst}
    return reasons, burst_events


def build_comments(texts, row_numbers, scores, sentiments, topic_ids, flag_reasons, dates, ratings):
    """One entry per comment, used by the comment explorer."""
    comments = []
    for i, text in enumerate(texts):
        found = [
            {"type": flag_type, "reason": flag_reasons[flag_type][i]}
            for flag_type in FLAG_TYPES if i in flag_reasons[flag_type]
        ]
        has_date = dates is not None and pd.notna(dates.iloc[i])
        has_rating = ratings is not None and pd.notna(ratings.iloc[i])
        comments.append({
            "row": row_numbers[i],
            "text": text,
            "sentiment": str(sentiments[i]),
            "score": scores[i],
            "topic_id": int(topic_ids[i]),
            "flags": found,
            "date": dates.iloc[i].strftime("%Y-%m-%d") if has_date else None,
            "rating": str(ratings.iloc[i]) if has_rating else None,
        })
    return comments


def pick_flag_examples(comments, per_type=5):
    """A few examples of each flag for the dashboard."""
    examples = {flag_type: [] for flag_type in FLAG_TYPES}
    for comment in comments:
        for flag in comment["flags"]:
            if len(examples[flag["type"]]) < per_type:
                examples[flag["type"]].append(
                    {"row": comment["row"], "text": comment["text"], "reason": flag["reason"]}
                )
    return examples


def build_export(table, comments, topic_list):
    """The original table plus our new columns. Skipped comments stay empty."""
    names = {topic["id"]: topic["name"] for topic in topic_list}
    new_columns = pd.DataFrame({
        "textlens_sentiment": [c["sentiment"] for c in comments],
        "textlens_score": [c["score"] for c in comments],
        "textlens_topic": [names.get(c["topic_id"], "") for c in comments],
        "textlens_flags": [", ".join(f["type"] for f in c["flags"]) for c in comments],
        "textlens_flag_reasons": ["; ".join(f["reason"] for f in c["flags"]) for c in comments],
    }, index=[c["row"] - 1 for c in comments])
    # If someone uploads an earlier export again, replace the old columns.
    table = table.drop(columns=[name for name in new_columns.columns if name in table.columns])
    return table.join(new_columns)
