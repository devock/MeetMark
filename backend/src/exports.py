"""Export des transcriptions vers SRT, VTT, TXT et JSON.

Les transcriptions récentes disposent d'un fichier annexe `<id>.json`
contenant les segments horodatés exacts. Pour les anciennes transcriptions
(Markdown seul), les segments sont reconstruits depuis le Markdown : seuls
les instants de début y figurent, la fin de chaque segment est alors estimée
par le début du segment suivant.
"""

import json
import re
from pathlib import Path
from typing import Optional

from src.config import TRANSCRIPTIONS_DIR

EXPORT_FORMATS = ("srt", "vtt", "txt", "json")

_DIARIZED_LINE_RE = re.compile(r"^\*\*(?P<speaker>.+?)\*\* `(?P<time>\d{2,}:\d{2})`\s*$")
_PLAIN_LINE_RE = re.compile(r"^`(?P<time>\d{2,}:\d{2})` (?P<text>.+)$")
_FALLBACK_SEGMENT_SECONDS = 5.0


def _parse_mmss(value: str) -> float:
    mins, secs = value.split(":")
    return int(mins) * 60 + int(secs)


def _fmt_timestamp(seconds: float, ms_sep: str) -> str:
    seconds = max(0.0, seconds)
    hours = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int(round((seconds - int(seconds)) * 1000))
    return f"{hours:02d}:{mins:02d}:{secs:02d}{ms_sep}{millis:03d}"


def load_segments(transcription_id: str, transcriptions_dir: Optional[Path] = None) -> Optional[list]:
    """Segments [{start, end, text, speaker?}] d'une transcription, ou None si introuvable."""
    d = transcriptions_dir or TRANSCRIPTIONS_DIR
    sidecar = d / f"{transcription_id}.json"
    if sidecar.exists():
        try:
            data = json.loads(sidecar.read_text(encoding="utf-8"))
            segments = data.get("segments")
            if isinstance(segments, list):
                return segments
        except (json.JSONDecodeError, OSError):
            pass
    md = d / f"{transcription_id}.md"
    if md.exists():
        return parse_markdown_segments(md.read_text(encoding="utf-8"))
    return None


def parse_markdown_segments(content: str) -> list:
    """Reconstruit des segments approximatifs depuis le Markdown sauvegardé."""
    segments: list[dict] = []
    lines = content.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        m = _DIARIZED_LINE_RE.match(line)
        if m:
            # Le texte du tour de parole est sur la ou les lignes suivantes
            texts = []
            j = i + 1
            while j < len(lines) and not _DIARIZED_LINE_RE.match(lines[j]):
                if lines[j].strip():
                    texts.append(lines[j].strip())
                j += 1
            segments.append({
                "start": _parse_mmss(m.group("time")),
                "end": None,
                "speaker": m.group("speaker"),
                "text": " ".join(texts),
            })
            i = j
            continue
        m = _PLAIN_LINE_RE.match(line)
        if m:
            segments.append({
                "start": _parse_mmss(m.group("time")),
                "end": None,
                "text": m.group("text").strip(),
            })
        i += 1

    # Fin estimée : début du segment suivant, ou durée forfaitaire pour le dernier
    for idx, seg in enumerate(segments):
        if seg["end"] is None:
            if idx + 1 < len(segments):
                seg["end"] = segments[idx + 1]["start"]
            else:
                seg["end"] = seg["start"] + _FALLBACK_SEGMENT_SECONDS
    return segments


def _cue_text(seg: dict) -> str:
    speaker = seg.get("speaker")
    text = (seg.get("text") or "").strip()
    return f"{speaker}: {text}" if speaker else text


def to_srt(segments: list) -> str:
    blocks = []
    for i, seg in enumerate(segments, start=1):
        start = _fmt_timestamp(seg["start"], ",")
        end = _fmt_timestamp(seg.get("end") or seg["start"], ",")
        blocks.append(f"{i}\n{start} --> {end}\n{_cue_text(seg)}")
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def to_vtt(segments: list) -> str:
    blocks = ["WEBVTT"]
    for seg in segments:
        start = _fmt_timestamp(seg["start"], ".")
        end = _fmt_timestamp(seg.get("end") or seg["start"], ".")
        blocks.append(f"{start} --> {end}\n{_cue_text(seg)}")
    return "\n\n".join(blocks) + "\n"


def to_txt(segments: list) -> str:
    lines = []
    previous_speaker = object()
    for seg in segments:
        speaker = seg.get("speaker")
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        if speaker and speaker != previous_speaker:
            lines.append(f"\n{speaker} :" if lines else f"{speaker} :")
            previous_speaker = speaker
        lines.append(text)
    return "\n".join(lines) + ("\n" if lines else "")


def to_json(segments: list) -> str:
    return json.dumps({"segments": segments}, ensure_ascii=False, indent=2)


def export_transcription(transcription_id: str, fmt: str, transcriptions_dir: Optional[Path] = None) -> Optional[dict]:
    """Contenu exporté + type MIME + extension, ou None si transcription introuvable."""
    if fmt not in EXPORT_FORMATS:
        raise ValueError(f"Format inconnu : {fmt}")
    segments = load_segments(transcription_id, transcriptions_dir)
    if segments is None:
        return None
    converters = {
        "srt": (to_srt, "application/x-subrip"),
        "vtt": (to_vtt, "text/vtt"),
        "txt": (to_txt, "text/plain"),
        "json": (to_json, "application/json"),
    }
    convert, media_type = converters[fmt]
    return {
        "content": convert(segments),
        "media_type": media_type,
        "filename": f"{transcription_id}.{fmt}",
    }
