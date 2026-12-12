"""Red flags: copied comments, abusive comments and suspicious bursts.

Flags are risk signals, not proof. Every flag carries a reason.
The functions work with positions (0, 1, 2...) in the list of comments and return
{position: reason}. `row_numbers` gives the number shown to the user.
"""

import re
from collections import Counter, defaultdict

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

import config
from cleaning import split_words

TOXICITY_MODEL_PATH = config.MODELS_FOLDER / "toxicity.joblib"

# Small back-up list of strong words. "\w*" also catches endings such as "-ing".
ABUSIVE_WORDS = re.compile(
    r"\b(fuck\w*|motherfuck\w*|shit|shitty|bullshit|bitch\w*|bastard\w*|asshole\w*|"
    r"cunt\w*|dickhead\w*|idiots?|morons?|scumbags?)\b",
    re.IGNORECASE,
)


def make_duplicate_key(cleaned):
    """Same words in the same order = same key, whatever the punctuation."""
    return " ".join(split_words(cleaned))


def group_same_texts(cleaned_texts):
    """Return {key: positions}, only for comments that are long enough to be suspicious."""
    groups = defaultdict(list)
    for position, cleaned in enumerate(cleaned_texts):
        key = make_duplicate_key(cleaned)
        if len(key.split()) >= config.DUPLICATE_MIN_WORDS:
            groups[key].append(position)
    return groups


def find_exact_duplicates(cleaned_texts, row_numbers):
    reasons = {}
    for positions in group_same_texts(cleaned_texts).values():
        if len(positions) < 2:
            continue
        for position in positions:
            other = positions[0] if position != positions[0] else positions[1]
            reasons[position] = (
                f"Same text appears {len(positions)} times (e.g. comment #{row_numbers[other]})"
            )
    return reasons


def find_near_duplicates(cleaned_texts, row_numbers):
    """Compare every comment with every other one, a chunk of rows at a time.

    A full 20,000 x 20,000 table would not fit in memory; a chunk of rows does.
    """
    # Compare each distinct text once: exact copies have their own flag already.
    groups = group_same_texts(cleaned_texts)
    if len(groups) < 2:
        return {}

    keys = list(groups)
    matrix = TfidfVectorizer(token_pattern=r"(?u)\b\w+\b", dtype=np.float32).fit_transform(keys)
    transposed = matrix.T.tocsr()

    reasons = {}
    for start in range(0, len(keys), config.SIMILARITY_CHUNK_ROWS):
        chunk = matrix[start:start + config.SIMILARITY_CHUNK_ROWS]
        # TF-IDF rows have length 1, so this multiplication gives the cosine similarity.
        similarity = (chunk @ transposed).tocoo()
        rows = similarity.row + start
        is_match = (similarity.data >= config.NEAR_DUPLICATE_SIMILARITY) & (rows != similarity.col)

        best_match = {}
        for row, column, value in zip(
            rows[is_match], similarity.col[is_match], similarity.data[is_match]
        ):
            if row not in best_match or value > best_match[row][1]:
                best_match[row] = (column, value)

        for row, (column, value) in best_match.items():
            percent = min(99, int(value * 100))  # 100% is reserved for exact copies
            other = row_numbers[groups[keys[column]][0]]
            for position in groups[keys[row]]:
                reasons[position] = f"{percent}% similar to comment #{other}"
    return reasons


def count_generic_comments(cleaned_texts):
    """Short repeated texts such as 'good product'. Information only, not a red flag."""
    counts = Counter()
    for cleaned in cleaned_texts:
        key = make_duplicate_key(cleaned)
        if key and len(key.split()) < config.DUPLICATE_MIN_WORDS:
            counts[key] += 1
    repeated = [(text, n) for text, n in counts.most_common() if n >= config.GENERIC_MIN_REPEATS]
    return {
        "total": sum(n for _, n in repeated),
        "examples": [{"text": text, "count": n} for text, n in repeated[:10]],
    }


def load_toxicity_model():
    """Return the trained model, or None if it is missing or cannot be opened."""
    try:
        return joblib.load(TOXICITY_MODEL_PATH)
    except Exception:
        return None


def find_abusive(cleaned_texts, model):
    reasons = {}
    if model is not None:
        chances = model.predict_proba(cleaned_texts)[:, 1]
        for position, chance in enumerate(chances):
            long_enough = len(split_words(cleaned_texts[position])) >= config.TOXICITY_MIN_WORDS
            if long_enough and chance >= config.TOXICITY_THRESHOLD:
                reasons[position] = f"Abusive-language score {int(chance * 100)}% (trained model)"

    for position, cleaned in enumerate(cleaned_texts):
        match = ABUSIVE_WORDS.search(cleaned)
        if match and position not in reasons:
            word = match.group(0)
            hidden = word[0] + "*" * (len(word) - 1)
            reasons[position] = f'Contains an abusive word ("{hidden}")'
    return reasons


def find_bursts(dates, duplicate_positions):
    """Days with far more comments than usual, many of them copies.

    Returns (events, reasons). Only the copied comments of such a day are flagged.
    """
    days = dates.dt.floor("D")
    counts = days.value_counts().sort_index()
    if counts.empty:
        return [], {}
    all_days = range((counts.index.max() - counts.index.min()).days + 1)
    if len(all_days) < config.BURST_MIN_DAYS:
        return [], {}
    # Days without any comment count as zero. The order does not matter for an average.
    daily_counts = np.zeros(len(all_days))
    daily_counts[: len(counts)] = counts.to_numpy()
    average = daily_counts.mean()
    limit = average + config.BURST_STANDARD_DEVIATIONS * daily_counts.std()

    events = []
    reasons = {}
    for day, count in counts.items():
        if count <= limit or count < config.BURST_MIN_COMMENTS:
            continue
        positions = np.flatnonzero((days == day).to_numpy()).tolist()
        copied = [position for position in positions if position in duplicate_positions]
        share = len(copied) / count
        if share < config.BURST_DUPLICATE_SHARE:
            continue
        day_text = day.strftime("%Y-%m-%d")
        reason = (
            f"{int(count)} comments on {day_text} (usual: about {average:.1f} a day), "
            f"{share:.0%} of them copied"
        )
        events.append({"date": day_text, "count": int(count), "reason": reason})
        for position in copied:
            reasons[position] = reason
    return events, reasons
