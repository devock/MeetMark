import copy
import json
from pathlib import Path
from platformdirs import user_data_dir

CONFIG_DIR = Path(user_data_dir("meetmark", appauthor=False))

# Migration depuis l'ancien nom du projet (owhisper) : on déplace le répertoire
# de données (config, modèles, transcriptions) vers le nouveau nom.
_LEGACY_DIR = Path(user_data_dir("owhisper", appauthor=False))
if _LEGACY_DIR.exists() and not CONFIG_DIR.exists():
    try:
        _LEGACY_DIR.rename(CONFIG_DIR)
    except OSError:
        pass  # ancien backend encore ouvert : on repartira d'un répertoire neuf

CONFIG_FILE = CONFIG_DIR / "config.json"
TRANSCRIPTIONS_DIR = CONFIG_DIR / "transcriptions"

# Prompts par défaut : rédigés en anglais, mais la réponse doit suivre la
# langue de la transcription fournie. Seuls les noms sont localisés (UI).
_LANGUAGE_RULE = (
    "Write the entire report — including the section headings — in the same "
    "language as the transcript. Rely only on the content of the transcript, "
    "without inventing anything."
)

DEFAULT_REPORT_PROMPTS = {
    "reunion": (
        "You are an assistant that writes professional meeting minutes.\n"
        "From the transcript below (speakers are identified), write meeting minutes "
        "in Markdown format, with the following sections:\n\n"
        "## Attendees\n"
        "## Agenda\n"
        "## Topics discussed\n"
        "## Decisions made\n"
        "## Action items (who does what, by when)\n\n"
        f"{_LANGUAGE_RULE} "
        "If a piece of information is missing, write \"not specified\" (in the transcript's language)."
    ),
    "entretien": (
        "You are an assistant that writes interview reports.\n"
        "From the transcript below (speakers are identified), write an interview report "
        "in Markdown format, with the following sections:\n\n"
        "## Context and purpose of the interview\n"
        "## People present\n"
        "## Topics covered\n"
        "## Answers and key points\n"
        "## Conclusion and next steps\n\n"
        f"{_LANGUAGE_RULE} "
        "If a piece of information is missing, write \"not specified\" (in the transcript's language)."
    ),
    "discussion": (
        "You are an assistant that summarizes conversations.\n"
        "From the transcript below (speakers are identified), write a summary of the "
        "discussion in Markdown format, with the following sections:\n\n"
        "## Context\n"
        "## Summary of the discussion\n"
        "## Position of each participant\n"
        "## Points of agreement and disagreement\n"
        "## Conclusion\n\n"
        f"{_LANGUAGE_RULE}"
    ),
}

_TEMPLATE_NAMES = {
    "fr": {
        "reunion": "Compte rendu de réunion",
        "entretien": "Compte rendu d'entretien",
        "discussion": "Compte rendu de discussion",
    },
    "en": {
        "reunion": "Meeting minutes",
        "entretien": "Interview report",
        "discussion": "Discussion summary",
    },
}

DEFAULT_REPORT_TEMPLATES_FR = [
    {"id": tid, "name": _TEMPLATE_NAMES["fr"][tid], "prompt": prompt}
    for tid, prompt in DEFAULT_REPORT_PROMPTS.items()
]

DEFAULT_REPORT_TEMPLATES_EN = [
    {"id": tid, "name": _TEMPLATE_NAMES["en"][tid], "prompt": prompt}
    for tid, prompt in DEFAULT_REPORT_PROMPTS.items()
]

POST_PROCESS_PROMPTS = {
    "fr": (
        "Tu corriges des textes dictés à la voix. Réécris le texte ci-dessous en corrigeant "
        "la ponctuation, les fautes et les hésitations, sans changer le sens ni le style. "
        "Réponds uniquement avec le texte corrigé, sans commentaire."
    ),
    "en": (
        "You clean up voice-dictated text. Rewrite the text below, fixing punctuation, "
        "mistakes and hesitations, without changing its meaning or style. "
        "Reply with the corrected text only, without any comment."
    ),
}


def default_report_templates(language: str = "fr") -> list:
    base = DEFAULT_REPORT_TEMPLATES_EN if language == "en" else DEFAULT_REPORT_TEMPLATES_FR
    return copy.deepcopy(base)


DEFAULTS = {
    "hotkey": "<ctrl>+<shift>+r",
    "hotkey_mode": "toggle",  # toggle | push_to_talk
    "model": "base",
    "language": "auto",
    "task": "transcribe",  # transcribe | translate (traduction vers l'anglais)
    "device": "auto",
    "compute_type": "int8",
    "extra_prompt": "",
    "hf_token": "",
    "output_mode": "insert",
    "input_device": "",  # vide = périphérique d'entrée par défaut
    "capture_source": "mic",  # mic | system | both
    "ui_language": "fr",  # fr | en
    "post_process_enabled": False,
    "post_process_model": "",  # vide = modèle de résumé
    "post_process_prompt": POST_PROCESS_PROMPTS["fr"],
    "ollama_url": "http://127.0.0.1:11434",
    "summary_engine": "ollama",
    "summary_model": "gemma3n:latest",
    "summary_cli_command": "claude -p",
    "report_templates": DEFAULT_REPORT_TEMPLATES_FR,
}


def default_config(language: str = "fr") -> dict:
    cfg = copy.deepcopy(DEFAULTS)
    cfg["ui_language"] = language
    cfg["report_templates"] = default_report_templates(language)
    cfg["post_process_prompt"] = POST_PROCESS_PROMPTS.get(language, POST_PROCESS_PROMPTS["fr"])
    return cfg


def load_config():
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, encoding="utf-8") as f:
                data = json.load(f)
            return {**copy.deepcopy(DEFAULTS), **data}
        except (json.JSONDecodeError, OSError):
            pass
    return copy.deepcopy(DEFAULTS)


def save_config(config):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
