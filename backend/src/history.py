"""Historique persisté des dictées micro (fichier JSON dans le répertoire de config)."""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.config import CONFIG_DIR

HISTORY_FILE = CONFIG_DIR / "history.json"
MAX_ENTRIES = 100


def _load(history_file: Optional[Path] = None) -> list:
    f = history_file or HISTORY_FILE
    if f.exists():
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
        except (json.JSONDecodeError, OSError):
            pass
    return []


def _save(entries: list, history_file: Optional[Path] = None):
    f = history_file or HISTORY_FILE
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")


def list_entries(history_file: Optional[Path] = None) -> list:
    """Entrées de la plus récente à la plus ancienne."""
    return _load(history_file)


def add_entry(text: str, history_file: Optional[Path] = None) -> dict:
    entry = {
        "id": str(int(time.time() * 1000)),
        "date": datetime.now().isoformat(timespec="seconds"),
        "text": text,
    }
    entries = _load(history_file)
    entries.insert(0, entry)
    _save(entries[:MAX_ENTRIES], history_file)
    return entry


def delete_entry(entry_id: str, history_file: Optional[Path] = None) -> bool:
    entries = _load(history_file)
    remaining = [e for e in entries if e.get("id") != entry_id]
    if len(remaining) == len(entries):
        return False
    _save(remaining, history_file)
    return True


def clear(history_file: Optional[Path] = None):
    _save([], history_file)
