"""Tests légers de l'API REST (sans lifespan : ni hotkey, ni téléchargement de modèle).

Nécessitent les dépendances complètes du backend (faster-whisper, sounddevice…) ;
ils sont ignorés automatiquement si elles ne sont pas installées (CI allégée).
"""

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sounddevice")
pytest.importorskip("faster_whisper")

from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402

client = TestClient(main.app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_models():
    resp = client.get("/models")
    assert resp.status_code == 200
    assert "base" in resp.json()["models"]


def test_audio_devices():
    resp = client.get("/audio-devices")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data["devices"], list)
    assert isinstance(data["loopback_available"], bool)


def test_history_endpoints():
    resp = client.get("/history")
    assert resp.status_code == 200
    assert isinstance(resp.json()["entries"], list)


def test_search_endpoint():
    resp = client.get("/transcriptions/search", params={"q": ""})
    assert resp.status_code == 200
    assert resp.json()["results"] == []


def test_export_unknown_format():
    resp = client.get("/transcriptions/xyz/export/doc")
    assert resp.status_code == 400


def test_export_unknown_transcription():
    resp = client.get("/transcriptions/inexistant-xyz/export/srt")
    assert resp.status_code == 404


def test_summarize_requires_text():
    resp = client.post("/summarize", json={"text": "", "template_id": "reunion"})
    assert resp.status_code == 400
