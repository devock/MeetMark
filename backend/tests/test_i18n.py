import pytest

from src import i18n


@pytest.fixture(autouse=True)
def reset_language():
    yield
    i18n.set_language("fr")


def test_default_language_is_french():
    i18n.set_language("fr")
    assert i18n.tr("transcribing") == "Transcription en cours…"


def test_english():
    i18n.set_language("en")
    assert i18n.tr("transcribing") == "Transcribing…"


def test_unknown_language_falls_back_to_french():
    i18n.set_language("de")
    assert i18n.get_language() == "fr"


def test_unknown_key_returns_key():
    assert i18n.tr("cle_inexistante") == "cle_inexistante"


def test_formatting():
    i18n.set_language("fr")
    assert "42" in i18n.tr("unknown_format", fmt="42")


def test_all_french_keys_have_english():
    fr = set(i18n._STRINGS["fr"])
    en = set(i18n._STRINGS["en"])
    assert fr == en
