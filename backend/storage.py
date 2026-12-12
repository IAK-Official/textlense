"""Saves uploads and results as temporary files, and deletes them after 24 hours.

There is no database: every upload and every analysis gets a random id (UUID),
and its files are named after that id.
"""

import json
import time
import uuid

import config


class NotFoundError(Exception):
    """The id is invalid, or its files no longer exist."""


def new_id():
    return str(uuid.uuid4())


def check_id(value):
    """Accept only a real UUID, so nobody can sneak in a path such as '../../secret'."""
    try:
        return str(uuid.UUID(value))
    except (ValueError, AttributeError, TypeError):
        raise NotFoundError("This id is not valid.")


def build_path(file_id, ending):
    config.TEMP_FOLDER.mkdir(parents=True, exist_ok=True)
    return config.TEMP_FOLDER / f"{check_id(file_id)}{ending}"


def find_path(file_id, ending):
    path = build_path(file_id, ending)
    if not path.exists():
        raise NotFoundError("Not found. Files are deleted after 24 hours, so please upload again.")
    return path


def save_json(file_id, ending, data):
    """Write to a side file first, so a reader never sees a half-written result."""
    path = build_path(file_id, ending)
    side_file = path.with_name(path.name + ".writing")
    side_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    side_file.replace(path)


def load_json(file_id, ending):
    return json.loads(find_path(file_id, ending).read_text(encoding="utf-8"))


def delete_old_files():
    if not config.TEMP_FOLDER.exists():
        return
    oldest_allowed = time.time() - config.DELETE_AFTER_HOURS * 3600
    for path in config.TEMP_FOLDER.iterdir():
        try:
            if path.is_file() and path.stat().st_mtime < oldest_allowed:
                path.unlink()
        except OSError:
            pass  # the file is in use or already gone; the next clean-up will retry
