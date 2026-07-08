from src.config import DEFAULTS, default_config, default_report_templates


def test_defaults_contain_new_keys():
    for key in (
        "hotkey_mode", "task", "input_device", "capture_source", "ui_language",
        "post_process_enabled", "post_process_model", "post_process_prompt",
    ):
        assert key in DEFAULTS


def test_default_config_localizes_templates():
    fr = default_config("fr")
    en = default_config("en")
    assert fr["ui_language"] == "fr"
    assert en["ui_language"] == "en"
    assert fr["report_templates"][0]["name"] == "Compte rendu de réunion"
    assert en["report_templates"][0]["name"] == "Meeting minutes"
    assert fr["post_process_prompt"] != en["post_process_prompt"]


def test_template_prompts_are_english_and_language_agnostic():
    # Les prompts par défaut sont en anglais et identiques quelle que soit la
    # langue d'interface ; la réponse doit suivre la langue de la transcription.
    fr = default_report_templates("fr")
    en = default_report_templates("en")
    assert [t["prompt"] for t in fr] == [t["prompt"] for t in en]
    for tpl in fr:
        assert "same language as the transcript" in tpl["prompt"]


def test_default_config_returns_copies():
    a = default_config("fr")
    a["report_templates"][0]["name"] = "modifié"
    b = default_config("fr")
    assert b["report_templates"][0]["name"] == "Compte rendu de réunion"


def test_templates_share_ids_across_languages():
    fr_ids = [t["id"] for t in default_report_templates("fr")]
    en_ids = [t["id"] for t in default_report_templates("en")]
    assert fr_ids == en_ids
