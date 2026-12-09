"""Saves every finished pitch to a small JSON file so you can track progress."""
import json
import os
import tempfile

from config import DATA_DIR

FILE = DATA_DIR / "sessions.json"


def load_sessions() -> list:
    try:
        with open(FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, list) else []
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return []


def _write(sessions: list) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=DATA_DIR, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(sessions, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, FILE)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def save_session(entry: dict) -> None:
    sessions = load_sessions()
    sessions.append(entry)
    _write(sessions[-200:])


def clear_sessions() -> None:
    _write([])
