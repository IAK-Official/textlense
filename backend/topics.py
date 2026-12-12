"""Finds topics without any labels.

1. TF-IDF turns each comment into numbers: words that are frequent in one comment
   but rare in the others get a high value.
2. K-means groups comments with similar numbers.
3. The silhouette score (how well separated the groups are) picks the number of groups.
"""

import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics import silhouette_score

import config

NO_TOPIC = -1  # for comments that contain none of the known words

# Left-overs of words like "don't", plus filler words that say nothing about a topic.
EXTRA_STOP_WORDS = [
    "don", "didn", "doesn", "isn", "wasn", "won", "wouldn", "couldn", "haven", "ve", "ll", "re",
    "dont", "didnt", "doesnt", "im", "ive", "just", "really", "got", "did", "does", "amp",
]
# Feeling words say how people feel, not what they talk about. Sentiment covers them already.
FEELING_WORDS = [
    "good", "great", "best", "better", "nice", "excellent", "awesome", "amazing", "perfect",
    "love", "loves", "loved", "like", "likes", "liked", "happy", "bad", "worst", "terrible",
    "awful", "horrible", "poor", "hate", "thanks", "thank", "please", "recommend",
]
STOP_WORDS = list(ENGLISH_STOP_WORDS.union(EXTRA_STOP_WORDS, FEELING_WORDS))
WORDS_WITHOUT_NUMBERS = r"(?u)\b[^\W\d_]{2,}\b"


def build_tfidf(cleaned_texts):
    """Return (matrix, words), or (None, None) if there are no usable words."""
    small_file = len(cleaned_texts) < config.SMALL_FILE_ROWS
    vectorizer = TfidfVectorizer(
        stop_words=STOP_WORDS,
        token_pattern=WORDS_WITHOUT_NUMBERS,
        ngram_range=(1, 2),  # single words and two-word phrases
        max_features=config.MAX_FEATURES,
        min_df=config.MIN_DF_SMALL if small_file else config.MIN_DF,
        sublinear_tf=True,
    )
    try:
        matrix = vectorizer.fit_transform(cleaned_texts)
    except ValueError:  # every word was a stop word or too rare
        return None, None
    return matrix, vectorizer.get_feature_names_out()


def group_comments(matrix):
    """Try 3 to 10 groups and keep the best. Returns (labels, scores)."""
    has_words = matrix.getnnz(axis=1) > 0
    usable = matrix[has_words]
    labels = np.full(matrix.shape[0], NO_TOPIC)

    random = np.random.default_rng(config.RANDOM_SEED)
    sample_size = min(config.SILHOUETTE_SAMPLE, usable.shape[0])
    sample_rows = random.choice(usable.shape[0], sample_size, replace=False)

    best_score = None
    best_labels = None
    scores = []
    for topic_count in range(config.MIN_TOPICS, config.MAX_TOPICS + 1):
        if topic_count >= usable.shape[0]:
            break
        model = KMeans(n_clusters=topic_count, n_init=3, random_state=config.RANDOM_SEED)
        found = model.fit_predict(usable)

        groups_in_sample = len(set(found[sample_rows]))
        if groups_in_sample < 2 or groups_in_sample >= sample_size:
            continue  # silhouette needs at least two groups
        score = float(silhouette_score(usable[sample_rows], found[sample_rows], metric="cosine"))
        scores.append({"topics": topic_count, "score": round(score, 4)})
        if best_score is None or score > best_score:
            best_score = score
            best_labels = found

    if best_labels is None:
        return None, []
    labels[has_words] = best_labels
    return labels, scores


def top_words(average_weights, words, how_many):
    """The words with the highest weight, without repeats such as 'battery' + 'battery life'."""
    chosen = []
    for index in np.argsort(average_weights)[::-1]:
        if average_weights[index] <= 0 or len(chosen) == how_many:
            break
        word = str(words[index])
        parts = set(word.split())
        already_covered = any(parts & set(other.split()) for other in chosen)
        if not already_covered:
            chosen.append(word)
    return chosen


def describe_topics(matrix, words, labels):
    """For each topic: its keywords and its most typical comments, largest topic first."""
    topics = []
    for label in sorted(set(labels.tolist()) - {NO_TOPIC}):
        rows = np.flatnonzero(labels == label)
        center = np.asarray(matrix[rows].mean(axis=0)).ravel()
        closeness = matrix[rows] @ center  # higher = closer to the middle of the topic
        typical_rows = rows[np.argsort(closeness)[::-1]]
        topics.append({
            "old_label": label,
            "keywords": top_words(center, words, config.KEYWORDS_PER_TOPIC),
            "typical_rows": typical_rows.tolist(),
            "size": len(rows),
        })
    topics.sort(key=lambda topic: topic["size"], reverse=True)
    return topics


def find_topics(cleaned_texts):
    """Run all steps. Returns None if no topics can be found."""
    matrix, words = build_tfidf(cleaned_texts)
    if matrix is None or (matrix.getnnz(axis=1) > 0).sum() <= config.MIN_TOPICS:
        return None
    labels, scores = group_comments(matrix)
    if labels is None:
        return None

    topics = describe_topics(matrix, words, labels)
    # Renumber so that topic 0 is the largest.
    new_labels = np.full(len(labels), NO_TOPIC)
    for new_number, topic in enumerate(topics):
        new_labels[labels == topic.pop("old_label")] = new_number
        topic["id"] = new_number

    return {
        "labels": new_labels, "topics": topics, "scores": scores,
        "matrix": matrix, "words": words,
    }
