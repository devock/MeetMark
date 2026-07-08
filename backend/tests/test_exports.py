import json

from src.exports import (
    export_transcription,
    parse_markdown_segments,
    to_json,
    to_srt,
    to_txt,
    to_vtt,
)

SEGMENTS = [
    {"start": 0.0, "end": 2.5, "text": "Bonjour à tous."},
    {"start": 2.5, "end": 5.0, "text": "Commençons la réunion."},
]

DIARIZED_SEGMENTS = [
    {"start": 0.0, "end": 2.5, "speaker": "Alice", "text": "Bonjour à tous."},
    {"start": 2.5, "end": 5.0, "speaker": "Bob", "text": "Merci Alice."},
]


def test_to_srt_format():
    srt = to_srt(SEGMENTS)
    assert "1\n00:00:00,000 --> 00:00:02,500\nBonjour à tous." in srt
    assert "2\n00:00:02,500 --> 00:00:05,000\nCommençons la réunion." in srt


def test_to_srt_includes_speaker():
    srt = to_srt(DIARIZED_SEGMENTS)
    assert "Alice: Bonjour à tous." in srt
    assert "Bob: Merci Alice." in srt


def test_to_vtt_format():
    vtt = to_vtt(SEGMENTS)
    assert vtt.startswith("WEBVTT\n\n")
    assert "00:00:00.000 --> 00:00:02.500" in vtt


def test_to_txt_groups_by_speaker():
    txt = to_txt(DIARIZED_SEGMENTS)
    assert "Alice :" in txt
    assert "Bob :" in txt


def test_to_json_roundtrip():
    data = json.loads(to_json(SEGMENTS))
    assert data["segments"] == SEGMENTS


def test_parse_markdown_plain():
    md = "# Transcription — test\n\n## Transcription\n\n`00:00` Bonjour.\n\n`00:05` Au revoir.\n"
    segments = parse_markdown_segments(md)
    assert len(segments) == 2
    assert segments[0]["start"] == 0
    assert segments[0]["end"] == 5  # borné par le début du segment suivant
    assert segments[1]["text"] == "Au revoir."


def test_parse_markdown_diarized():
    md = (
        "# Transcription — test\n\n## Transcription\n\n"
        "**Alice** `00:00`\n\nBonjour à tous.\n\n"
        "**Bob** `00:12`\n\nMerci.\n"
    )
    segments = parse_markdown_segments(md)
    assert len(segments) == 2
    assert segments[0]["speaker"] == "Alice"
    assert segments[0]["text"] == "Bonjour à tous."
    assert segments[1]["start"] == 12


def test_export_from_sidecar(tmp_path):
    (tmp_path / "abc.md").write_text("# Transcription — abc\n", encoding="utf-8")
    (tmp_path / "abc.json").write_text(
        json.dumps({"segments": SEGMENTS}), encoding="utf-8"
    )
    result = export_transcription("abc", "srt", transcriptions_dir=tmp_path)
    assert result is not None
    assert result["filename"] == "abc.srt"
    assert "00:00:02,500" in result["content"]


def test_export_fallback_markdown(tmp_path):
    (tmp_path / "old.md").write_text(
        "# Transcription — old\n\n`00:00` Texte.\n", encoding="utf-8"
    )
    result = export_transcription("old", "vtt", transcriptions_dir=tmp_path)
    assert result is not None
    assert "WEBVTT" in result["content"]


def test_export_missing_returns_none(tmp_path):
    assert export_transcription("nope", "srt", transcriptions_dir=tmp_path) is None
