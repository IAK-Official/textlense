"""Trains the abusive-language model on the Jigsaw Toxic Comment data and measures it.

Needs training/data/train.csv (see training/data/README.md).
Run from the backend folder:  python training/train_toxicity.py
"""

import json
import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

sys.path.append(str(Path(__file__).resolve().parent.parent))
import cleaning  # noqa: E402
import config  # noqa: E402

SAMPLE_ROWS = 50_000


def measure(true_labels, chances, threshold):
    predicted = chances >= threshold
    return {
        "threshold": threshold,
        "precision": round(precision_score(true_labels, predicted, zero_division=0), 4),
        "recall": round(recall_score(true_labels, predicted), 4),
        "f1": round(f1_score(true_labels, predicted), 4),
        "confusion_matrix": confusion_matrix(true_labels, predicted).tolist(),
    }


def main():
    path = config.TRAINING_DATA_FOLDER / "train.csv"
    if not path.exists():
        sys.exit(f"Missing {path}\nSee training/data/README.md for the download link.")

    data = pd.read_csv(path, usecols=["comment_text", "toxic"]).dropna()
    data["cleaned"] = data["comment_text"].map(cleaning.clean_text)
    data = data[data["cleaned"] != ""].drop_duplicates(subset="cleaned")
    if len(data) > SAMPLE_ROWS:
        data = data.sample(SAMPLE_ROWS, random_state=config.RANDOM_SEED)

    train, test = train_test_split(
        data, test_size=0.2, random_state=config.RANDOM_SEED, stratify=data["toxic"]
    )
    model = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=50_000, sublinear_tf=True),
        # Only about 10% of comments are toxic. "balanced" makes those count more.
        LogisticRegression(max_iter=1000, class_weight="balanced"),
    )
    model.fit(train["cleaned"], train["toxic"])

    chances = model.predict_proba(test["cleaned"])[:, 1]
    metrics = {
        "dataset": "Jigsaw Toxic Comment Classification (Wikipedia comments)",
        "train_rows": len(train),
        "test_rows": len(test),
        "toxic_share": round(float(data["toxic"].mean()), 4),
        "roc_auc": round(roc_auc_score(test["toxic"], chances), 4),
        "at_default_threshold": measure(test["toxic"], chances, 0.5),
        "at_app_threshold": measure(test["toxic"], chances, config.TOXICITY_THRESHOLD),
    }
    joblib.dump(model, config.MODELS_FOLDER / "toxicity.joblib", compress=3)
    (config.MODELS_FOLDER / "toxicity_metrics.json").write_text(
        json.dumps(metrics, indent=2), encoding="utf-8"
    )
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
