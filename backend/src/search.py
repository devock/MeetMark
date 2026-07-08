"""Recherche plein texte dans les transcriptions sauvegardées (Markdown)."""

import re
from pathlib import Path
from typing import Optional

from src.config import TRANSCRIPTIONS_DIR

EXCERPT_RADIUS = 60  # caractères de contexte de part et d'autre de la correspondance
MAX_MATCHES_PER_FILE = 3


def _excerpt(content: str, start: int, end: int) -> str:
    left = max(0, start - EXCERPT_RADIUS)
    right = min(len(content), end + EXCERPT_RADIUS)
    excerpt = content[left:right].replace("\n", " ").strip()
    prefix = "…" if left > 0 else ""
    suffix = "…" if right < len(content) else ""
    return f"{prefix}{excerpt}{suffix}"


def search_transcriptions(query: str, transcriptions_dir: Optional[Path] = None) -> list:
    """Transcriptions contenant `query` (insensible à la casse), avec extraits."""
    query = query.strip()
    if not query:
        return []
    d = transcriptions_dir or TRANSCRIPTIONS_DIR
    if not d.exists():
        return []
    pattern = re.compile(re.escape(query), re.IGNORECASE)
    results = []
    for f in sorted(d.glob("*.md"), reverse=True):
        try:
            content = f.read_text(encoding="utf-8")
        except OSError:
            continue
        matches = list(pattern.finditer(content))
        if not matches:
            continue
        first_line = content.splitlines()[0] if content else ""
        title = first_line.lstrip("# ").strip() if first_line.startswith("#") else f.stem
        results.append({
            "id": f.stem,
            "title": title,
            "match_count": len(matches),
            "excerpts": [
                _excerpt(content, m.start(), m.end())
                for m in matches[:MAX_MATCHES_PER_FILE]
            ],
        })
    return results
