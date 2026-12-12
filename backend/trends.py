"""Changes over time, and a comparison of two groups (e.g. low and high ratings)."""

import numpy as np
import pandas as pd

import config
from sentiment import count_sentiments
from topics import top_words

PERIOD_CODES = {"day": "D", "week": "W", "month": "M"}


def choose_period(dates):
    """Short date ranges are shown per day, longer ones per week or month."""
    days = (dates.max() - dates.min()).days
    if days <= config.DAILY_UP_TO_DAYS:
        return "day"
    if days <= config.WEEKLY_UP_TO_DAYS:
        return "week"
    return "month"


def build_trends(dates, sentiments, topic_ids):
    """One entry per time period: comment count, % negative and % per topic."""
    known = dates.notna().to_numpy()
    if not known.any():
        return None
    period = choose_period(dates[known])
    code = PERIOD_CODES[period]
    data = pd.DataFrame({
        "period": dates[known].dt.tz_localize(None).dt.to_period(code).to_numpy(),
        "negative": (sentiments == "negative")[known],
        "topic": topic_ids[known],
    })
    groups = {name: group for name, group in data.groupby("period")}

    points = []
    for current in pd.period_range(data["period"].min(), data["period"].max(), freq=code):
        label = current.start_time.strftime("%Y-%m" if period == "month" else "%Y-%m-%d")
        group = groups.get(current)
        count = 0 if group is None else len(group)
        if count < config.MIN_COMMENTS_FOR_PERCENT:
            # Too few comments for a meaningful percentage: show only the count.
            points.append({"period": label, "count": count, "negative_percent": None, "topics": {}})
            continue
        shares = group["topic"].value_counts(normalize=True)
        points.append({
            "period": label,
            "count": count,
            "negative_percent": round(100 * float(group["negative"].mean()), 1),
            "topics": {
                str(topic): round(100 * float(share), 1)
                for topic, share in shares.items() if topic >= 0
            },
        })
    return {"period": period, "points": points}


def split_into_groups(ratings):
    """Decide which two groups to compare. Returns [(name, mask), (name, mask)] or None."""
    filled = ratings.dropna().astype(str).str.strip()
    numbers = pd.to_numeric(ratings, errors="coerce")
    is_numeric = len(filled) > 0 and numbers.notna().sum() / len(filled) >= 0.8

    if is_numeric and numbers.min() >= 1 and 3 < numbers.max() <= 5:
        return [("Low ratings (1–2)", numbers <= 2), ("High ratings (4–5)", numbers >= 4)]
    if is_numeric:
        low = numbers.quantile(0.25)
        high = numbers.quantile(0.75)
        if low < high:
            return [(f"Lowest 25% (up to {low:g})", numbers <= low),
                    (f"Highest 25% (from {high:g})", numbers >= high)]

    # Text categories: compare the two most common ones.
    common = filled.value_counts().head(2)
    if len(common) < 2:
        return None
    stripped = ratings.fillna("").astype(str).str.strip()
    return [(str(name), stripped == name) for name in common.index]


def compare_groups(ratings, sentiments, topic_result):
    """Compare sentiment, topics and typical words of the two groups."""
    groups = split_into_groups(ratings)
    if groups is None or any(mask.sum() < config.MIN_GROUP_SIZE for _, mask in groups):
        return None

    masks = [mask.to_numpy(dtype=bool) for _, mask in groups]
    matrix = topic_result["matrix"]
    averages = [np.asarray(matrix[np.flatnonzero(mask)].mean(axis=0)).ravel() for mask in masks]

    result = []
    for index, (name, _) in enumerate(groups):
        mask = masks[index]
        # Words used much more in this group than in the other one.
        difference = averages[index] - averages[1 - index]
        labels = topic_result["labels"][mask]
        result.append({
            "name": name,
            "count": int(mask.sum()),
            "sentiment": count_sentiments(sentiments[mask]),
            "topics": {
                str(topic["id"]): round(100 * float((labels == topic["id"]).mean()), 1)
                for topic in topic_result["topics"]
            },
            "keywords": top_words(difference, topic_result["words"], config.KEYWORDS_PER_TOPIC),
        })
    return result
