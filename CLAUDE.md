# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

> **⚠️ CONSIGNE IMPORTANTE : ce fichier doit évoluer avec le projet.**
> À chaque évolution du code (nouvelle fonctionnalité, changement d'architecture, nouvelle commande, nouveau paramètre de configuration, nouvel endpoint…), mettre à jour ce fichier CLAUDE.md dans le même commit pour qu'il reste le reflet fidèle du projet.

## Vue d'ensemble

**MeetMark** est une application desktop de transcription vocale 100 % locale basée sur Whisper (via `faster-whisper`). Un raccourci clavier global déclenche l'enregistrement micro (et/ou de l'audio système) ; le texte transcrit est affiché, copié ou collé automatiquement. Le projet est destiné à être publié en open-source (licence MIT, README bilingue EN/FR, CONTRIBUTING.md, CI GitHub Actions).

## Commandes

```bash
# Installer les dépendances Python (backend)
python -m pip install -r backend/requirements.txt
# + dépendances de dev (tests, lint)
python -m pip install -r backend/requirements-dev.txt

# Installer les dépendances Node et compiler le CSS Tailwind
cd frontend
npm install
npm run build:css        # compilation unique
npm run watch:css        # mode watch pendant le développement

# Lancer l'application complète (Linux/macOS)
./start.sh

# Lancer manuellement (deux terminaux)
cd backend && python main.py     # backend seul, port 8765
cd frontend && npm start         # Electron (lance aussi le backend en child_process)

# Tests et lint
python -m pytest backend/tests   # tests backend (les tests API sont ignorés si faster-whisper absent)
ruff check backend               # lint Python (config : ruff.toml à la racine)
cd frontend && npx eslint .      # lint JS (config : frontend/eslint.config.mjs)

# Créer les exécutables (electron-builder, sortie dans frontend/dist — gitignoré)
cd frontend
npm run build:icons              # génère build/icon.ico + build/icon.png depuis le SVG (inclus dans les scripts dist:*)
npm run dist:win                 # Windows : installateur NSIS + exécutable portable
npm run dist:win:portable        # Windows : exécutable portable seul
npm run dist:linux               # AppImage + deb Linux (à lancer sous Linux/WSL de préférence)
npm run dist                     # les deux
```

Notes :
- Sous Windows, deux versions de Python sont installées : utiliser `python -m pip` (le backend tourne sur Python 3.14).
- `npm start` (Electron) **lance lui-même le backend** en sous-processus et tue tout processus déjà présent sur le port 8765 — inutile de démarrer le backend séparément dans ce cas.

## CI / Releases

- `.github/workflows/ci.yml` : sur push/PR — ruff + pytest (dépendances légères uniquement) côté backend, eslint + build CSS côté frontend.
- `.github/workflows/release.yml` : sur tag `v*` — build electron-builder Windows (NSIS + portable) + Linux (AppImage + deb) et publication sur la GitHub Release (`releaseType: release`, publiée directement — pas de brouillon). **Important : le tag doit correspondre à la version de `frontend/package.json`** (ex. version `1.0.0` → tag `v1.0.0`), electron-builder publie sous cette version. **electron-updater** (intégré dans `frontend/main.js`, config `publish` dans `package.json`) utilise ces releases pour la mise à jour automatique des apps packagées.

## Architecture

```
┌─────────────────────────────┐   WebSocket ws://localhost:8765/ws  + REST
│  Frontend Electron          │ ◄──────────────────────────────────►
│  main.js / preload.js /     │
│  src/renderer.js (vanilla)  │
│  src/i18n.js / Tailwind CSS │
└──────────┬──────────────────┘
           │ child_process (spawn python main.py)
           ▼
┌─────────────────────────────┐
│  Backend Python (FastAPI)   │  backend/main.py
│  uvicorn sur 127.0.0.1:8765 │
└─────────────────────────────┘
```

- **Communication** : messages JSON sur WebSocket (`/ws`) pour le temps réel (statut, niveau micro, transcription, chunks de résumé), REST pour les opérations ponctuelles. Aucun accès réseau externe sauf Hugging Face Hub (téléchargement des modèles) et Ollama local.
- Le travail lourd (transcription, diarisation, résumé) est exécuté dans des **workers en threads daemon** avec callbacks `on_done` / `on_error` / `on_status` / `on_progress` qui rebroadcast vers le frontend via `_broadcast_sync`.

### Backend (`backend/`)

| Fichier | Rôle |
|---|---|
| `main.py` | Application FastAPI : endpoints REST + WebSocket, orchestration enregistrement/transcription, livraison du texte (presse-papier / collage simulé Ctrl+V via pynput), post-traitement Ollama optionnel, historique des dictées |
| `check_requirements.py` | Vérifie que les paquets de requirements.txt sont installés (JSON sur stdout) ; appelé par Electron au lancement |
| `src/config.py` | Configuration persistée via `platformdirs` (`%LOCALAPPDATA%\meetmark\config.json` sous Windows), valeurs par défaut, templates de comptes rendus (`default_config(lang)` : **noms localisés FR/EN, prompts en anglais** avec consigne de répondre dans la langue de la transcription) |
| `src/i18n.py` | Traduction FR/EN des messages backend visibles par l'utilisateur (`set_language` au chargement de la config, `tr("clé")` partout ailleurs) |
| `src/hotkey_manager.py` | Raccourci clavier global (pynput) — mode `toggle` (GlobalHotKeys) ou `push_to_talk` (Listener press/release) |
| `src/audio/recorder.py` | Capture micro (sounddevice, périphérique sélectionnable) et/ou **audio système** (loopback WASAPI / moniteur Pulse via `soundcard`), mixage en mode `both`, callback de niveau RMS pour le VU-mètre ; `list_input_devices()`, `loopback_available()` |
| `src/audio/transcriber.py` | Transcription temps réel (faster-whisper, tâche `transcribe`/`translate`), téléchargement des modèles avec progression |
| `src/audio/file_transcriber.py` | Transcription de fichiers audio avec diarisation optionnelle (pyannote.audio, nécessite un token HF), export Markdown horodaté + **sidecar JSON de segments** dans `<config>/transcriptions/`, gestion CRUD (liste, lecture, renommage fichier/locuteurs — sidecar inclus, suppression) |
| `src/exports.py` | Export des transcriptions en **SRT / VTT / TXT / JSON** depuis le sidecar (ou reconstruction approximative depuis le Markdown pour les anciennes) |
| `src/history.py` | Historique persisté des dictées micro (`<config>/history.json`, 100 entrées max) |
| `src/search.py` | Recherche plein texte (insensible à la casse) dans les transcriptions Markdown, avec extraits |
| `src/summarizer.py` | Génération de comptes rendus : via Ollama (streaming NDJSON) ou via une commande CLI (par défaut `claude -p`) ; `post_process_text()` pour la dictée intelligente (appel Ollama bloquant) |
| `tests/` | Tests pytest (config, exports, historique, recherche, i18n, API) — les tests API sont ignorés si les dépendances lourdes manquent |

### Frontend (`frontend/`)

| Fichier | Rôle |
|---|---|
| `main.js` | Process principal Electron : vérification des prérequis Python au lancement (via `backend/check_requirements.py`, résultat mémorisé dans `userData/requirements-check.json` avec hash de requirements.txt), fenêtre d'installation (`src/setup.html`) si Python ou des paquets manquent (pip install streamé), spawn/kill du backend, fenêtre principale (état taille persisté), fenêtre overlay VU-mètre (always-on-top, click-through), system tray, dialogues de sauvegarde (`save-report`, `save-file` pour les exports), **auto-update electron-updater** en app packagée |
| `preload.js` | Pont IPC sécurisé (contextIsolation activé) — expose `saveReport`, `saveFile`, `openPath`, `openExternal`… |
| `src/i18n.js` | Dictionnaires FR/EN, `t("clé")` pour les chaînes dynamiques, `applyI18n(lang)` applique `data-i18n` / `data-i18n-placeholder` / `data-i18n-title` / `data-i18n-html` |
| `src/renderer.js` | Toute la logique UI : connexion WebSocket, onglets, paramètres, transcription de fichiers, exports, recherche, historiques, comptes rendus |
| `src/index.html` / `src/overlay.html` | Fenêtre principale et overlay VU-mètre |
| `src/assets/meetmark-icon.svg` | Icône de l'application (copie de `assets/logo/meetmark-icon.svg`, la source de vérité) — utilisée en `<img>` dans la sidebar et setup.html, et rendue en bitmap à l'exécution pour le tray et les fenêtres (fenêtre offscreen + `capturePage`, le tray n'accepte pas le SVG) |
| `scripts/build-icons.js` | Génère `build/icon.ico` (Windows, 16→256 px) et `build/icon.png` (Linux, 512 px) depuis le SVG via `@resvg/resvg-js` + `png-to-ico` — appelé par les scripts `dist:*` et la CI de release (`build/` est gitignoré) |
| `eslint.config.mjs` | Config ESLint (flat config) |

Design de l'interface (issu d'un projet Claude Design) : thème clair (`#f4f2f8`) avec accents en dégradé violet→rose (`#7c6bff`→`#ff6b9d`), **navigation par sidebar** (Microphone, Fichier audio, Compte rendu, Paramètres), bandeau de statut en haut (pastille + raccourci), overlay VU-mètre en pastille sombre avec minuteur. Les classes composants (`.nav-item`, `.btn-gradient`, `.field`, `.card`, `.dropzone`…) sont définies dans `src/styles/input.css` ; la palette nommée (`ink`, `mist`, `haze`, `lav`, `rose`…) dans `tailwind.config.js`. Recompiler avec `npm run build:css` après toute modification.

## Fonctionnalités

1. **Transcription à la volée** : raccourci global (défaut `Ctrl+Shift+R`, mode bascule ou **push-to-talk**) ou bouton « Démarrer / Arrêter » de l'onglet Microphone (message WS `toggle_recording`) → enregistrement micro et/ou **audio système** (`capture_source` : `mic`/`system`/`both`) → transcription Whisper (ou **traduction vers l'anglais** si `task=translate` — non supportée par `large-v3-turbo`, distillé sans données de traduction ; l'UI affiche un avertissement) → **post-traitement Ollama optionnel** (dictée intelligente) → livraison selon `output_mode` : `insert` (affichage), `clipboard` (copie), `clipboard_paste` (copie + Ctrl+V simulé). Chaque dictée est ajoutée à l'**historique** (panneau latéral de l'onglet Microphone).
2. **Overlay VU-mètre** : petite fenêtre flottante en bas de l'écran pendant l'enregistrement, affichant le niveau micro (broadcast `level` throttlé à 50 ms, échelle dB -60→0).
3. **Transcription de fichiers audio** (`POST /transcribe-file`) : upload, transcription avec progression, **diarisation** optionnelle (identification des locuteurs, nombre de locuteurs forçable), résultat sauvegardé en Markdown + sidecar JSON de segments.
4. **Gestion des transcriptions** : liste, consultation, renommage du fichier et des locuteurs, suppression, **recherche plein texte**, **export SRT/VTT/TXT/JSON** (`/transcriptions/...`).
5. **Comptes rendus / résumés** (`POST /summarize`) : à partir d'une transcription, génération streaming via **Ollama** (modèle configurable, `num_ctx` 16384) ou via une **commande CLI** (défaut `claude -p`). Modèles de prompts configurables (`report_templates` — prompts par défaut en anglais, la réponse suit la langue de la transcription ; seuls les noms sont localisés FR/EN). Pendant la génération, la carte de résultat affiche une barre de progression indéterminée avec temps écoulé et nombre de caractères reçus. Sauvegarde en `.md` via dialogue natif.
6. **Téléchargement des modèles Whisper** avec progression (pourcentage + débit) diffusée au frontend.
7. **Paramètres** persistés : langue de l'interface (`ui_language` fr/en), modèle (`tiny`→`large-v3`), langue, tâche (`task`), raccourci + mode (`hotkey_mode`), device/compute_type, micro (`input_device`), source de capture (`capture_source`), prompt additionnel, token HF, mode de sortie, dictée intelligente (`post_process_enabled/model/prompt`), moteur et modèle de résumé, URL Ollama.
8. **i18n** : interface FR/EN (`frontend/src/i18n.js`) et messages backend FR/EN (`backend/src/i18n.py`) pilotés par `ui_language`. `reset_config` restaure les valeurs par défaut dans la langue courante.
9. **Auto-update** : electron-updater vérifie les GitHub Releases au lancement (app packagée uniquement).

## API Backend (résumé)

- `WS /ws` — temps réel ; messages entrants : `toggle_recording`, `update_config`, `reset_config` (rétablit les valeurs par défaut dans la langue courante), `get_config` ; sortants : `status` (dont état `postprocessing`), `config`, `transcription`, `history_entry`, `level`, `error`, `download_progress`, `file_status`, `file_progress`, `file_transcription_done`, `summary_chunk`.
- `GET /health`, `GET|POST /config`, `GET /models`, `GET /audio-devices` (micros + dispo loopback)
- `GET /history`, `DELETE /history`, `DELETE /history/{id}` — historique des dictées
- `POST /transcribe-file` (multipart : `file`, `diarize`, `language`, `num_speakers`) ; `POST /transcribe-file/cancel` annule la transcription en cours (la requête initiale répond alors 499)
- `GET /ollama/models`, `POST /summarize`
- `GET /transcriptions`, `GET /transcriptions/search?q=`, `GET /transcriptions/{id}/export/{srt|vtt|txt|json}`, `GET|DELETE /transcriptions/{id}`, `POST /transcriptions/{id}/rename`, `POST /transcriptions/{id}/speaker`

## Conventions

- Interface utilisateur et messages : **traduisibles FR/EN** — toute nouvelle chaîne visible passe par `t()` / `data-i18n` côté frontend et `tr()` côté backend (ajouter la clé dans les deux langues).
- Commentaires de code et documentation interne : en français.
- Modification du raccourci, du mode de raccourci ou du modèle via `update_config` : le backend redémarre le hotkey manager / déclenche le téléchargement du modèle automatiquement.
- `setup.html` (fenêtre d'installation des prérequis) reste en français uniquement pour l'instant (s'exécute avant le chargement de la config).
