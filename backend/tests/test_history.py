from src import history


def test_add_and_list(tmp_path):
    f = tmp_path / "history.json"
    history.add_entry("première dictée", history_file=f)
    entry = history.add_entry("seconde dictée", history_file=f)
    entries = history.list_entries(history_file=f)
    assert len(entries) == 2
    assert entries[0]["text"] == "seconde dictée"  # plus récente en premier
    assert entries[0]["id"] == entry["id"]
    assert "date" in entries[0]


def test_delete_entry(tmp_path):
    f = tmp_path / "history.json"
    entry = history.add_entry("à supprimer", history_file=f)
    assert history.delete_entry(entry["id"], history_file=f) is True
    assert history.list_entries(history_file=f) == []
    assert history.delete_entry("inexistant", history_file=f) is False


def test_clear(tmp_path):
    f = tmp_path / "history.json"
    history.add_entry("a", history_file=f)
    history.clear(history_file=f)
    assert history.list_entries(history_file=f) == []


def test_max_entries(tmp_path):
    f = tmp_path / "history.json"
    for i in range(history.MAX_ENTRIES + 10):
        history.add_entry(f"dictée {i}", history_file=f)
    assert len(history.list_entries(history_file=f)) == history.MAX_ENTRIES


def test_corrupt_file_returns_empty(tmp_path):
    f = tmp_path / "history.json"
    f.write_text("{pas du json", encoding="utf-8")
    assert history.list_entries(history_file=f) == []
