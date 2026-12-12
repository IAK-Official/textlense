"""All limits, thresholds and model names live here, so they are easy to find and change."""

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_FOLDER = Path(__file__).resolve().parent
load_dotenv(BACKEND_FOLDER.parent / ".env")

# --- Folders ---
TEMP_FOLDER = BACKEND_FOLDER / "temp_data"
SAMPLES_FOLDER = BACKEND_FOLDER / "samples"
MODELS_FOLDER = BACKEND_FOLDER / "models"
TRAINING_DATA_FOLDER = BACKEND_FOLDER / "training" / "data"

# --- Uploads ---
MAX_FILE_MB = 20
MAX_ROWS = 20_000            # larger files are randomly sampled down to this
ALLOWED_EXTENSIONS = [".csv", ".xlsx"]
PREVIEW_ROWS = 5
DELETE_AFTER_HOURS = 24

# --- Cleaning ---
MIN_COMMENT_CHARACTERS = 3
MIN_COMMENTS_FOR_TOPICS = 50  # fewer than this: sentiment only
NON_ENGLISH_NOTICE_SHARE = 0.20

# --- Sentiment (the standard VADER cut-offs) ---
POSITIVE_THRESHOLD = 0.05
NEGATIVE_THRESHOLD = -0.05

# --- Topics ---
MAX_FEATURES = 5_000
MIN_DF = 3                   # a word must appear in at least 3 comments...
MIN_DF_SMALL = 1             # ...or 1 comment when the file is small
SMALL_FILE_ROWS = 200
MIN_TOPICS = 3
MAX_TOPICS = 10
SILHOUETTE_SAMPLE = 3_000    # silhouette is slow, so score a sample
KEYWORDS_PER_TOPIC = 8
SAMPLES_PER_TOPIC = 5        # shown in the dashboard, not sent to the AI
RANDOM_SEED = 42             # same file in = same result out

# --- Red flags ---
DUPLICATE_MIN_WORDS = 5
NEAR_DUPLICATE_SIMILARITY = 0.90
SIMILARITY_CHUNK_ROWS = 500  # compare 500 rows at a time to protect memory
GENERIC_MIN_REPEATS = 3
TOXICITY_THRESHOLD = 0.80    # stricter than 0.5, to avoid accusing normal comments
TOXICITY_MIN_WORDS = 3       # one or two words are too little for the model to judge
BURST_MIN_DAYS = 14
BURST_MIN_COMMENTS = 10
BURST_STANDARD_DEVIATIONS = 3
BURST_DUPLICATE_SHARE = 0.30

# --- Trends and comparison ---
DAILY_UP_TO_DAYS = 60
WEEKLY_UP_TO_DAYS = 365
MIN_VALID_DATE_SHARE = 0.50
MIN_COMMENTS_FOR_PERCENT = 5  # with 1 or 2 comments, "100% negative" means nothing
MIN_GROUP_SIZE = 5

# --- AI (Google Gemini) ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "").strip() or "gemini-3.5-flash-lite"
GEMINI_TIMEOUT_SECONDS = 30
MAX_AI_SAMPLES = 10          # privacy limit: never send more comments than this
MAX_AI_SAMPLE_CHARACTERS = 200
