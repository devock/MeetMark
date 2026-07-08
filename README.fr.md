<p align="center"><img src="assets/logo/meetmark-icon.svg" width="90" alt="Logo MeetMark"></p>

# MeetMark

> 🇬🇧 [English version](README.md)

**MeetMark** est une application desktop de transcription vocale 100 % locale basée sur [Whisper](https://github.com/openai/whisper) (via [faster-whisper](https://github.com/SYSTRAN/faster-whisper)). Appuyez sur un raccourci clavier global n'importe où, parlez, et récupérez votre transcription — affichée, copiée ou collée directement dans l'application active. Pas de cloud, pas de compte : votre audio ne quitte jamais votre machine.

![CI](https://github.com/devock/MeetMark/actions/workflows/ci.yml/badge.svg)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

<!-- TODO : ajouter des captures d'écran/GIF dans docs/screenshots/ et les référencer ici -->

## Fonctionnalités

- 🎙️ **Dictée à la volée** avec raccourci global (bascule ou push-to-talk), sélection du micro et overlay VU-mètre flottant
- 🔊 **Capture de l'audio système** (loopback WASAPI / moniteur PulseAudio) — transcrivez ce que vous entendez, seul ou mixé avec le micro (idéal pour les visios)
- 📄 **Transcription de fichiers audio/vidéo** avec progression, annulation et **diarisation** optionnelle (pyannote.audio)
- 🗣️ **Renommage des locuteurs**, bibliothèque de transcriptions avec **recherche plein texte**, historique des dictées
- 📤 **Exports** : Markdown, **sous-titres SRT / VTT**, TXT, JSON
- 🌍 **Mode traduction** (tâche Whisper `translate` → anglais — non supporté par le modèle `large-v3-turbo`) et interface en **français / anglais**
- ✨ **Dictée intelligente** : post-traitement optionnel du texte dicté par un LLM local (Ollama) — ponctuation, hésitations, fautes
- 📝 **Comptes rendus** : synthèses structurées générées depuis les transcriptions via **Ollama** ou n'importe quelle **commande CLI** (`claude -p`, `copilot -p`…), avec modèles de prompts personnalisables
- ⚡ GPU (CUDA) ou CPU, téléchargement automatique des modèles avec progression, mises à jour automatiques via GitHub Releases

## Architecture

```
┌─────────────────────────────┐   WebSocket ws://localhost:8765/ws + REST
│  Frontend Electron          │ ◄────────────────────────────────────────►
│  JS vanilla + Tailwind CSS  │
└──────────┬──────────────────┘
           │ child_process (spawn python main.py)
           ▼
┌─────────────────────────────┐
│  Backend Python (FastAPI)   │  enregistrement · transcription Whisper ·
│  uvicorn sur 127.0.0.1:8765 │  diarisation · comptes rendus · raccourci
└─────────────────────────────┘
```

Les seuls accès réseau sont Hugging Face Hub (téléchargement des modèles) et votre instance Ollama locale.

## Prérequis

| Outil | Version minimale |
|-------|-----------------|
| Python | 3.11+ |
| Node.js | 18+ |
| npm | 9+ |

Optionnel : un GPU NVIDIA (CUDA) pour accélérer la transcription, [Ollama](https://ollama.com) pour les comptes rendus et la dictée intelligente, un [token Hugging Face](https://huggingface.co/settings/tokens) pour la diarisation.

## Installation

Téléchargez l'installateur pour votre plateforme depuis la page [Releases](https://github.com/devock/MeetMark/releases), ou lancez depuis les sources :

```bash
# 1. Cloner le dépôt
git clone https://github.com/devock/MeetMark.git
cd MeetMark

# 2. Installer les dépendances Python
python -m pip install -r backend/requirements.txt

# 3. Installer les dépendances Node.js et compiler le CSS
cd frontend
npm install
npm run build:css

# 4. Lancer l'application (Electron lance lui-même le backend Python)
npm start
```

Sous Linux/macOS, `./start.sh` fait tout cela en une commande.

## Utilisation

1. L'application démarre et s'installe dans la barre système.
2. Appuyez sur **`Ctrl+Shift+R`** (raccourci par défaut) n'importe où pour démarrer l'enregistrement — appuyez à nouveau pour arrêter et transcrire (ou maintenez la touche en mode push-to-talk).
3. Le texte est affiché, copié dans le presse-papier ou collé dans l'application active selon le mode de sortie configuré.
4. Déposez un fichier audio/vidéo dans l'onglet **Fichier audio** pour une transcription longue avec diarisation, puis exportez-la en SRT/VTT/TXT/JSON.
5. Générez un **compte rendu** structuré depuis n'importe quelle transcription dans l'onglet dédié.

> **Première utilisation** : le modèle Whisper (`base`, ~74 Mo) est téléchargé automatiquement depuis Hugging Face Hub.

## Configuration

Tout se règle depuis l'onglet **Paramètres** : langue de l'interface, modèle Whisper (`tiny` → `large-v3`), langue audio, transcription/traduction, matériel (auto/CUDA/CPU), micro et source de capture, raccourci et mode du raccourci, mode de sortie, vocabulaire personnalisé, token Hugging Face, dictée intelligente, moteur de comptes rendus et modèles de prompts.

La configuration est sauvegardée dans :
- **Linux** : `~/.local/share/meetmark/config.json`
- **macOS** : `~/Library/Application Support/meetmark/config.json`
- **Windows** : `%LOCALAPPDATA%\meetmark\config.json`

## Notes par plateforme

- **Linux/Wayland** : les raccourcis globaux nécessitent XWayland. Lancez avec `DISPLAY=:0` ou utilisez une session X11. La capture de l'audio système utilise la source moniteur PulseAudio.
- **macOS** : accordez les permissions d'accessibilité dans *Préférences Système → Confidentialité → Accessibilité*. (Pas encore de build packagé — lancez depuis les sources.)
- **Windows** : exécutez en tant qu'administrateur si le raccourci global ne fonctionne pas. La capture de l'audio système utilise le loopback WASAPI.

## Développement

```bash
# Backend seul (port 8765)
cd backend && python main.py

# Tailwind en mode watch
cd frontend && npm run watch:css

# Lint et tests
ruff check backend
cd frontend && npx eslint .
python -m pytest backend/tests
```

L'API REST/WebSocket est documentée dans [CLAUDE.md](CLAUDE.md) (notes d'architecture).

## Contribuer

Les contributions sont les bienvenues ! Voir [CONTRIBUTING.md](CONTRIBUTING.md). Pour les changements importants, ouvrez d'abord une issue.

## Licence

[MIT](LICENSE)
