"""Traduction des messages backend visibles par l'utilisateur (FR / EN).

La langue est définie au chargement de la configuration (`ui_language`)
via `set_language`, puis les modules appellent `tr("clé", var=...)`.
"""

_STRINGS = {
    "fr": {
        "loading_model": "Chargement du modèle…",
        "transcribing": "Transcription en cours…",
        "diarizing": "Diarisation en cours…",
        "diarizing_step": "Diarisation en cours… ({step})",
        "saving": "Sauvegarde…",
        "starting": "Démarrage…",
        "transcription_cancelled": "Transcription annulée",
        "error_prefix": "Erreur : {error}",
        "clipboard_copy_failed": "Copie presse-papier impossible : {error}",
        "clipboard_paste_failed": "Collage automatique impossible : {error}",
        "capture_start_failed": "Impossible de démarrer la capture audio : {error}",
        "post_process_failed": "Post-traitement impossible ({error}) — texte brut livré",
        "system_capture_failed": "Capture de l'audio système impossible : {error}",
        "hotkey_failed": (
            "Impossible d'enregistrer le raccourci '{hotkey}'.\n"
            "Cause : {error}\n\n"
            "Sur Linux/Wayland, essayez de lancer l'app via XWayland.\n"
            "Sur macOS, accordez les permissions Accessibilité."
        ),
        "pyannote_missing": (
            "pyannote.audio n'est pas installé. "
            "Installez-le avec : pip install pyannote.audio"
        ),
        "hf_token_required": (
            "La diarisation requiert un token Hugging Face. "
            "Ajoutez-le dans les Paramètres."
        ),
        "missing_text": "Texte manquant",
        "unknown_report_type": "Type de compte rendu inconnu",
        "no_cli_command": "Aucune commande CLI configurée",
        "missing_labels": "Libellés manquants",
        "missing_name": "Nom manquant",
        "invalid_label": "Libellé invalide",
        "invalid_filename": "Nom de fichier invalide",
        "file_already_exists": "Un fichier porte déjà ce nom",
        "transcription_not_found": "Transcription introuvable",
        "entry_not_found": "Entrée introuvable",
        "unknown_format": "Format inconnu : {fmt}",
        "ollama_error": "Erreur Ollama : {error}",
        "ollama_unreachable": "Ollama injoignable ({reason}). Vérifiez qu'Ollama est lancé sur {url}.",
        "cli_launch_failed": "Impossible de lancer « {command} » : {error}",
        "cli_timeout": "La commande CLI a dépassé le délai de 10 minutes.",
        "cli_failed": "La commande « {command} » a échoué : {detail}",
        "cli_exit_code": "code de sortie {code}",
        "step_segmentation": "segmentation",
        "step_embeddings": "empreintes vocales",
        "step_speaker_counting": "comptage des locuteurs",
        "step_discrete_diarization": "attribution des locuteurs",
        "step_clustering": "regroupement",
        "md_title": "Transcription — {name}",
        "md_date": "Date :",
        "md_duration": "Durée :",
        "md_language": "Langue détectée :",
        "md_diarization": "Diarisation :",
        "md_yes": "Oui",
        "md_no": "Non",
        "md_section": "Transcription",
    },
    "en": {
        "loading_model": "Loading model…",
        "transcribing": "Transcribing…",
        "diarizing": "Diarizing…",
        "diarizing_step": "Diarizing… ({step})",
        "saving": "Saving…",
        "starting": "Starting…",
        "transcription_cancelled": "Transcription cancelled",
        "error_prefix": "Error: {error}",
        "clipboard_copy_failed": "Could not copy to clipboard: {error}",
        "clipboard_paste_failed": "Automatic paste failed: {error}",
        "capture_start_failed": "Could not start audio capture: {error}",
        "post_process_failed": "Post-processing failed ({error}) — raw text delivered",
        "system_capture_failed": "Could not capture system audio: {error}",
        "hotkey_failed": (
            "Could not register the hotkey '{hotkey}'.\n"
            "Cause: {error}\n\n"
            "On Linux/Wayland, try launching the app through XWayland.\n"
            "On macOS, grant Accessibility permissions."
        ),
        "pyannote_missing": (
            "pyannote.audio is not installed. "
            "Install it with: pip install pyannote.audio"
        ),
        "hf_token_required": (
            "Diarization requires a Hugging Face token. "
            "Add it in the Settings."
        ),
        "missing_text": "Missing text",
        "unknown_report_type": "Unknown report type",
        "no_cli_command": "No CLI command configured",
        "missing_labels": "Missing labels",
        "missing_name": "Missing name",
        "invalid_label": "Invalid label",
        "invalid_filename": "Invalid file name",
        "file_already_exists": "A file with this name already exists",
        "transcription_not_found": "Transcription not found",
        "entry_not_found": "Entry not found",
        "unknown_format": "Unknown format: {fmt}",
        "ollama_error": "Ollama error: {error}",
        "ollama_unreachable": "Ollama unreachable ({reason}). Check that Ollama is running on {url}.",
        "cli_launch_failed": "Could not launch “{command}”: {error}",
        "cli_timeout": "The CLI command exceeded the 10 minute timeout.",
        "cli_failed": "The command “{command}” failed: {detail}",
        "cli_exit_code": "exit code {code}",
        "step_segmentation": "segmentation",
        "step_embeddings": "voice embeddings",
        "step_speaker_counting": "speaker counting",
        "step_discrete_diarization": "speaker assignment",
        "step_clustering": "clustering",
        "md_title": "Transcript — {name}",
        "md_date": "Date:",
        "md_duration": "Duration:",
        "md_language": "Detected language:",
        "md_diarization": "Diarization:",
        "md_yes": "Yes",
        "md_no": "No",
        "md_section": "Transcript",
    },
}

_language = "fr"


def set_language(lang: str):
    global _language
    _language = lang if lang in _STRINGS else "fr"


def get_language() -> str:
    return _language


def tr(key: str, **kwargs) -> str:
    template = _STRINGS.get(_language, _STRINGS["fr"]).get(key) or _STRINGS["fr"].get(key, key)
    try:
        return template.format(**kwargs)
    except (KeyError, IndexError):
        return template
