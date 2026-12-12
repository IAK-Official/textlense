"""Sentiment analysis with VADER: each comment is positive, neutral or negative."""

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

import config

LABELS = ["positive", "neutral", "negative"]
analyzer = SentimentIntensityAnalyzer()


def label_from_score(score):
    if score >= config.POSITIVE_THRESHOLD:
        return "positive"
    if score <= config.NEGATIVE_THRESHOLD:
        return "negative"
    return "neutral"


def score_comments(texts):
    """Return one score per comment, from -1 (very negative) to +1 (very positive)."""
    return [analyzer.polarity_scores(text)["compound"] for text in texts]


def count_sentiments(labels):
    """Count each label and its share in percent."""
    labels = list(labels)
    total = len(labels)
    result = {}
    for label in LABELS:
        count = labels.count(label)
        percent = round(100 * count / total, 1) if total else 0
        result[label] = {"count": count, "percent": percent}
    return result
