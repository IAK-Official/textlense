"""Measures sentiment accuracy on tweets that were labelled by people.

Two methods are compared on the same 20% of tweets:
  1. VADER (ready-made, never saw this data)
  2. Our own TF-IDF + Logistic Regression model, trained on the other 80%

Run from the backend folder:  python training/evaluate_sentiment.py
"""

import json
import sys
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

sys.path.append(str(Path(__file__).resolve().parent.parent))
import cleaning  # noqa: E402
import config  # noqa: E402
import sentiment  # noqa: E402


def measure(true_labels, predicted):
    return {
        "accuracy": round(accuracy_score(true_labels, predicted), 4),
        "macro_f1": round(f1_score(true_labels, predicted, average="macro"), 4),
        # Rows = true label, columns = predicted label
        "confusion_matrix": confusion_matrix(true_labels, predicted, labels=sentiment.LABELS).tolist(),
    }


def predict_with_vader(texts):
    scores = sentiment.score_comments([cleaning.remove_noise(text) for text in texts])
    return [sentiment.label_from_score(score) for score in scores]


def main():
    data = pd.read_csv(config.TRAINING_DATA_FOLDER / "Tweets.csv")
    data["cleaned"] = data["text"].map(cleaning.clean_text)
    # The same tweet must not be in both the training and the test part.
    data = data.drop_duplicates(subset="cleaned")

    train, test = train_test_split(
        data, test_size=0.2, random_state=config.RANDOM_SEED, stratify=data["airline_sentiment"]
    )
    model = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
        LogisticRegression(max_iter=1000, class_weight="balanced"),
    )
    model.fit(train["cleaned"], train["airline_sentiment"])

    true_labels = test["airline_sentiment"]
    most_common = train["airline_sentiment"].mode()[0]
    metrics = {
        "dataset": "Twitter US Airline Sentiment",
        "train_rows": len(train),
        "test_rows": len(test),
        "labels": sentiment.LABELS,
        "baseline": {  # always guessing the most common label
            "label": most_common,
            "accuracy": round(float((true_labels == most_common).mean()), 4),
        },
        "vader": measure(true_labels, predict_with_vader(test["text"])),
        "trained_model": measure(true_labels, model.predict(test["cleaned"])),
    }
    path = config.MODELS_FOLDER / "sentiment_metrics.json"
    path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
