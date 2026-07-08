from src.search import search_transcriptions


def _write(tmp_path, name, content):
    (tmp_path / f"{name}.md").write_text(content, encoding="utf-8")


def test_search_finds_matches(tmp_path):
    _write(tmp_path, "a", "# Transcription — a\n\nOn parle du budget annuel ici.")
    _write(tmp_path, "b", "# Transcription — b\n\nRien d'intéressant.")
    results = search_transcriptions("budget", transcriptions_dir=tmp_path)
    assert len(results) == 1
    assert results[0]["id"] == "a"
    assert results[0]["match_count"] == 1
    assert "budget" in results[0]["excerpts"][0]


def test_search_case_insensitive(tmp_path):
    _write(tmp_path, "a", "# Titre\n\nLe BUDGET est validé.")
    assert search_transcriptions("budget", transcriptions_dir=tmp_path)


def test_search_empty_query(tmp_path):
    _write(tmp_path, "a", "contenu")
    assert search_transcriptions("   ", transcriptions_dir=tmp_path) == []


def test_search_missing_dir(tmp_path):
    assert search_transcriptions("x", transcriptions_dir=tmp_path / "absent") == []


def test_search_escapes_regex(tmp_path):
    _write(tmp_path, "a", "Un texte avec (parenthèses) dedans.")
    results = search_transcriptions("(parenthèses)", transcriptions_dir=tmp_path)
    assert len(results) == 1
