"""Reads CSV/Excel files and guesses which columns hold the text, date and rating."""

import csv
import io
import warnings

import pandas as pd

import config

SEPARATORS = [",", ";", "\t", "|"]
DATE_NAME_HINTS = ["date", "time", "created", "day"]
RATING_NAME_HINTS = ["rating", "score", "stars", "satisfaction"]
TEXT_NAME_HINTS = ["text", "review", "comment", "description", "feedback", "message", "answer"]


class LoadError(Exception):
    """The file cannot be used. The message is shown to the user."""


def read_table(file_bytes, extension):
    """Turn the uploaded file into a table. Every value is kept as text."""
    if extension == ".xlsx":
        table = read_excel(file_bytes)
    else:
        table = read_csv(file_bytes)

    table.columns = [str(name).strip() for name in table.columns]
    table = table.dropna(how="all")
    if table.empty:
        raise LoadError("The file has no data rows.")
    if not table.columns.is_unique:
        raise LoadError("Two columns have the same name. Please rename one and try again.")
    return table


def read_excel(file_bytes):
    try:
        return pd.read_excel(io.BytesIO(file_bytes), sheet_name=0, dtype=str, engine="openpyxl")
    except Exception:
        raise LoadError("This Excel file could not be read. Is it a valid .xlsx file?")


def read_csv(file_bytes):
    try:
        text = file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = file_bytes.decode("latin-1")
    if not text.strip():
        raise LoadError("The file is empty.")

    try:
        return pd.read_csv(
            io.StringIO(text), sep=detect_separator(text), dtype=str, on_bad_lines="skip"
        )
    except Exception:
        raise LoadError("This CSV file could not be read. Please check its format.")


def detect_separator(text):
    """Use the separator that splits the header row into the most columns."""
    header = text.lstrip().split("\n", 1)[0]
    best_separator = ","
    most_columns = 1
    for separator in SEPARATORS:
        columns = len(next(csv.reader([header], delimiter=separator)))
        if columns > most_columns:
            best_separator = separator
            most_columns = columns
    return best_separator


def limit_rows(table):
    """Randomly sample very large files. The original row order is kept."""
    if len(table) <= config.MAX_ROWS:
        return table
    return table.sample(config.MAX_ROWS, random_state=config.RANDOM_SEED).sort_index()


def parse_dates(values):
    """Turn text into dates. Values that are not dates become empty (NaT)."""
    values = values.astype("string").str.strip()
    # Plain numbers such as ratings or ids are not dates.
    values = values.mask(values.str.fullmatch(r"-?\d+(\.\d+)?").fillna(False).astype(bool))

    # 25/12/2026 can only be day-first, so one such value tells us the file's style.
    first_parts = values.str.extract(r"^(\d{1,2})[/.-]\d{1,2}[/.-]\d{2,4}")[0]
    day_first = bool((pd.to_numeric(first_parts, errors="coerce") > 12).any())

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return pd.to_datetime(
            values, errors="coerce", utc=True, format="mixed", dayfirst=day_first
        )


def suggest_columns(table):
    """Guess the text, date and rating columns. The user can change them."""
    sample = table.head(500)
    text_col = suggest_text_column(sample)
    date_col = suggest_date_column(sample, skip=[text_col])
    rating_col = suggest_rating_column(sample, skip=[text_col, date_col])
    return {"text_col": text_col, "date_col": date_col, "rating_col": rating_col}


def name_has_hint(name, hints):
    return any(hint in name.lower() for hint in hints)


def suggest_text_column(sample):
    """The text column usually has the longest values made of several words."""
    best_column = sample.columns[0]
    best_score = -1
    for column in sample.columns:
        values = sample[column].dropna().astype(str)
        if values.empty:
            continue
        score = values.str.split().str.len().mean()  # average number of words
        if name_has_hint(column, TEXT_NAME_HINTS):
            score = score * 1.5
        if score > best_score:
            best_column = column
            best_score = score
    return best_column


def suggest_date_column(sample, skip):
    candidates = [column for column in sample.columns if column not in skip]
    # Look at columns with a date-like name first.
    candidates.sort(key=lambda column: not name_has_hint(column, DATE_NAME_HINTS))
    for column in candidates:
        values = sample[column].dropna()
        if len(values) > 0 and parse_dates(values).notna().mean() >= 0.8:
            return column
    return None


def suggest_rating_column(sample, skip):
    for column in sample.columns:
        if column in skip or not name_has_hint(column, RATING_NAME_HINTS):
            continue
        numbers = pd.to_numeric(sample[column].dropna(), errors="coerce")
        if len(numbers) > 0 and numbers.notna().mean() >= 0.8:
            return column
    return None
