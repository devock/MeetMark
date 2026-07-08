<p align="center"><img src="assets/logo/meetmark-icon.svg" width="90" alt="MeetMark logo"></p>

# MeetMark

> 🇫🇷 [Version française](README.fr.md)

**MeetMark** is a 100% local desktop voice-transcription app built on [Whisper](https://github.com/openai/whisper) (via [faster-whisper](https://github.com/SYSTRAN/faster-whisper)). Press a global hotkey anywhere, speak, and get your transcript — displayed, copied, or pasted straight into the active application. No cloud, no account: your audio never leaves your machine.

![CI](https://github.com/devock/MeetMark/actions/workflows/ci.yml/badge.svg)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

<!-- TODO: add screenshots/GIF in docs/screenshots/ and reference them here -->

## Features

- 🎙️ **Live dictation** with a global hotkey (toggle or push-to-talk), microphone selection, and a floating VU-meter overlay
- 🔊 **System audio capture** (WASAPI loopback / PulseAudio monitor) — transcribe what you hear, alone or mixed with your mic (great for video calls)
- 📄 **Audio/video file transcription** with progress, cancellation, and optional **speaker diarization** (pyannote.audio)
- 🗣️ **Speaker renaming**, transcript library with **full-text search**, dictation history
- 📤 **Exports**: Markdown, **SRT / VTT subtitles**, TXT, JSON
- 🌍 **Translation mode** (Whisper `translate` task → English — not supported by the `large-v3-turbo` model) and interface in **English / French**
- ✨ **Smart dictation**: optional post-processing of dictated text by a local LLM (Ollama) — punctuation, hesitations, typos
- 📝 **Meeting reports**: structured summaries generated from transcripts via **Ollama** or any **CLI command** (`claude -p`, `copilot -p`…), with customizable prompt templates
- ⚡ GPU (CUDA) or CPU, automatic model download with progress, auto-updates via GitHub Releases

## Architecture

```
┌─────────────────────────────┐   WebSocket ws://localhost:8765/ws + REST
│  Electron frontend          │ ◄────────────────────────────────────────►
│  vanilla JS + Tailwind CSS  │
└──────────┬──────────────────┘
           │ child_process (spawn python main.py)
           ▼
┌─────────────────────────────┐
│  Python backend (FastAPI)   │  recording · Whisper transcription ·
│  uvicorn on 127.0.0.1:8765  │  diarization · summaries · hotkey
└─────────────────────────────┘
```

The only network access is Hugging Face Hub (model downloads) and your local Ollama instance.

## Requirements

| Tool | Minimum version |
|------|-----------------|
| Python | 3.11+ |
| Node.js | 18+ |
| npm | 9+ |

Optional: an NVIDIA GPU (CUDA) for faster transcription, [Ollama](https://ollama.com) for reports and smart dictation, a [Hugging Face token](https://huggingface.co/settings/tokens) for diarization.

## Installation

Download the installer for your platform from the [Releases](https://github.com/devock/MeetMark/releases) page, or run from source:

```bash
# 1. Clone the repository
git clone https://github.com/devock/MeetMark.git
cd MeetMark

# 2. Install the Python dependencies
python -m pip install -r backend/requirements.txt

# 3. Install the Node.js dependencies and build the CSS
cd frontend
npm install
npm run build:css

# 4. Start the app (Electron spawns the Python backend itself)
npm start
```

On Linux/macOS you can also use `./start.sh`, which does all of the above.

## Usage

1. The app starts and sits in the system tray.
2. Press **`Ctrl+Shift+R`** (default hotkey) anywhere to start recording — press again to stop and transcribe (or hold the key in push-to-talk mode).
3. The text is displayed, copied to the clipboard, or pasted into the active app, depending on the configured output mode.
4. Drop an audio/video file in the **Audio file** tab for long-form transcription with diarization, then export it as SRT/VTT/TXT/JSON.
5. Generate a structured **report** from any transcript in the Report tab.

> **First run**: the Whisper model (`base`, ~74 MB) is downloaded automatically from Hugging Face Hub.

## Configuration

Everything is configurable from the **Settings** tab: interface language, Whisper model (`tiny` → `large-v3`), audio language, transcribe/translate, hardware (auto/CUDA/CPU), microphone and capture source, hotkey and hotkey mode, output mode, custom vocabulary, Hugging Face token, smart dictation, report engine and prompt templates.

The configuration is stored in:
- **Linux**: `~/.local/share/meetmark/config.json`
- **macOS**: `~/Library/Application Support/meetmark/config.json`
- **Windows**: `%LOCALAPPDATA%\meetmark\config.json`

## Platform notes

- **Linux/Wayland**: global hotkeys require XWayland. Launch with `DISPLAY=:0` or use an X11 session. System audio capture uses the PulseAudio monitor source.
- **macOS**: grant Accessibility permissions in *System Preferences → Privacy → Accessibility*. (No packaged build yet — run from source.)
- **Windows**: run as administrator if the global hotkey does not work. System audio capture uses WASAPI loopback.

## Development

```bash
# Backend only (port 8765)
cd backend && python main.py

# Tailwind in watch mode
cd frontend && npm run watch:css

# Lint and tests
ruff check backend
cd frontend && npx eslint .
python -m pytest backend/tests
```

The REST/WebSocket API is documented in [CLAUDE.md](CLAUDE.md) (architecture notes, in French).

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md). For large changes, please open an issue first.

## License

[MIT](LICENSE)
