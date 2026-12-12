"""Cleans comments before analysis. The original text is always kept for display."""

import html
import re

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

import config

URL_PATTERN = re.compile(r"(https?://|www\.)\S+", re.IGNORECASE)
MENTION_PATTERN = re.compile(r"(?<!\w)@\w+")
REPEATED_PUNCTUATION = re.compile(r"([^\w\s])\1+")
SPACES = re.compile(r"\s+")
WORD_PATTERN = re.compile(r"\w+")

# Very common Roman Urdu words, used only to show a "results may be weaker" notice.
ROMAN_URDU_WORDS = {
    "hai", "hain", "nahi", "nahin", "bohat", "bahut", "acha", "achha", "achi", "kharab",
    "aur", "yeh", "mein", "kya", "tha", "thi", "bhi", "ka", "ki", "ke", "ko", "se",
    "raha", "rahi", "gaya", "kar", "karo", "wala", "bilkul", "lekin", "mera", "meri",
}


def remove_noise(text):
    """Remove links and @mentions but keep capitals and '!!!', which VADER uses."""
    text = html.unescape(text)  # "&amp;" becomes "&"
    text = URL_PATTERN.sub(" ", text)
    text = MENTION_PATTERN.sub(" ", text)
    return SPACES.sub(" ", text).strip()


def clean_text(text):
    """The version used for topics and duplicate checks."""
    text = remove_noise(text).lower()
    text = text.replace("’", "'")
    text = REPEATED_PUNCTUATION.sub(r"\1", text)
    return SPACES.sub(" ", text).strip()


def split_words(text):
    return WORD_PATTERN.findall(text.replace("'", ""))


def is_usable(text):
    """Skip empty, very short and emoji-only comments."""
    cleaned = clean_text(text)
    has_letters = any(character.isalpha() for character in cleaned)
    return has_letters and len(cleaned) >= config.MIN_COMMENT_CHARACTERS


def looks_non_english(cleaned):
    """A rough check, good enough to decide whether to show a notice."""
    words = split_words(cleaned)
    if len(words) < 4:
        return False
    if len(ROMAN_URDU_WORDS.intersection(words)) >= 2:
        return True
    # Nearly every longer English sentence has a common word like "the" or "is".
    return len(words) >= 6 and not ENGLISH_STOP_WORDS.intersection(words)
