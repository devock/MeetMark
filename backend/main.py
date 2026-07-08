import asyncio
import json
import math
import os
import sys
import tempfile
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")

sys.path.insert(0, os.path.dirname(__file__))

import uvicorn
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from src import history
from src.i18n import set_language, tr
from src.config import default_config, load_config, save_config
from src.exports import EXPORT_FORMATS, export_transcription
from src.hotkey_manager import HotkeyManager
from src.search import search_transcriptions
from src.audio.recorder import AudioRecorder, list_input_devices, loopback_available
from src.audio.transcriber import TranscriptionWorker, ModelDownloadWorker, is_model_downloaded
from src.summarizer import SummaryWorker, CliSummaryWorker, list_ollama_models, post_process_text
from src.audio.file_transcriber import (
    FileTranscriptionWorker,
    list_transcriptions,
    get_transcription,
    delete_transcription,
    rename_speaker,
    rename_transcription,
)

connected_clients: list[WebSocket] = []
_loop: asyncio.AbstractEventLoop | None = None
_recording = False
_config: dict = {}
_hotkey_manager: HotkeyManager | None = None
_last_level_ts = 0.0
_file_worker: FileTranscriptionWorker | None = None  # transcription de fichier en cours


def _on_audio_level(rms: float):
    global _last_level_ts
    now = time.monotonic()
    if now - _last_level_ts < 0.05:
        return
    _last_level_ts = now
    # Échelle dB : -60 dBFS → 0.0, 0 dBFS → 1.0
    db = 20 * math.log10(rms) if rms > 0 else -120.0
    level = max(0.0, min(1.0, (db + 60.0) / 60.0))
    _broadcast_sync({"type": "level", "value": round(level, 3)})


_recorder = AudioRecorder(on_level=_on_audio_level)


async def _broadcast(message: dict):
    data = json.dumps(message, ensure_ascii=False)
    for ws in list(connected_clients):
        try:
            await ws.send_text(data)
        except Exception:
            if ws in connected_clients:
                connected_clients.remove(ws)


def _broadcast_sync(message: dict):
    if _loop and not _loop.is_closed():
        asyncio.run_coroutine_threadsafe(_broadcast(message), _loop)


def _on_hotkey():
    global _recording
    if _recording:
        _stop_recording()
    else:
        _start_recording()


def _on_ptt_press():
    if not _recording:
        _start_recording()


def _on_ptt_release():
    if _recording:
        _stop_recording()


def _make_hotkey_manager() -> HotkeyManager:
    if _config.get("hotkey_mode") == "push_to_talk":
        return HotkeyManager(
            _config["hotkey"],
            mode="push_to_talk",
            on_press=_on_ptt_press,
            on_release=_on_ptt_release,
        )
    return HotkeyManager(_config["hotkey"], callback=_on_hotkey)


def _start_recording():
    global _recording
    try:
        _recorder.start(
            input_device=_config.get("input_device", ""),
            capture_source=_config.get("capture_source", "mic"),
        )
    except Exception as e:
        _broadcast_sync({"type": "error", "message": tr("capture_start_failed", error=e)})
        return
    _recording = True
    _broadcast_sync({"type": "status", "state": "recording"})


def _stop_recording():
    global _recording
    _recording = False
    audio_data = _recorder.stop()
    if audio_data is None or len(audio_data) == 0:
        _broadcast_sync({"type": "status", "state": "idle"})
        return
    _run_transcription(audio_data)


def _deliver_transcription(text: str):
    """Livre la transcription selon le mode configuré (insert / clipboard / clipboard_paste)."""
    if _config.get("post_process_enabled") and text.strip():
        _broadcast_sync({"type": "status", "state": "postprocessing"})
        try:
            model = _config.get("post_process_model") or _config.get("summary_model", "")
            text = post_process_text(
                text,
                _config.get("post_process_prompt", ""),
                model,
                _config.get("ollama_url", "http://127.0.0.1:11434"),
            )
        except Exception as e:
            _broadcast_sync({"type": "error", "message": tr("post_process_failed", error=e)})

    if text.strip():
        try:
            entry = history.add_entry(text)
            _broadcast_sync({"type": "history_entry", "entry": entry})
        except Exception:
            pass

    mode = _config.get("output_mode", "insert")
    _broadcast_sync({"type": "transcription", "text": text})
    if mode not in ("clipboard", "clipboard_paste") or not text.strip():
        return
    try:
        import pyperclip
        pyperclip.copy(text)
    except Exception as e:
        _broadcast_sync({"type": "error", "message": tr("clipboard_copy_failed", error=e)})
        return
    if mode == "clipboard_paste":
        try:
            from pynput.keyboard import Controller, Key
            kb = Controller()
            # Laisse le temps au presse-papier de se mettre à jour et aux touches
            # du raccourci d'être relâchées avant de simuler Ctrl+V.
            time.sleep(0.15)
            with kb.pressed(Key.ctrl):
                kb.press("v")
                kb.release("v")
        except Exception as e:
            _broadcast_sync({"type": "error", "message": tr("clipboard_paste_failed", error=e)})


def _run_transcription(audio_data):
    _broadcast_sync({"type": "status", "state": "transcribing"})
    worker = TranscriptionWorker(
        audio_data=audio_data,
        model_name=_config["model"],
        language=_config.get("language", "auto"),
        device=_config.get("device", "cpu"),
        compute_type=_config.get("compute_type", "int8"),
        extra_prompt=_config.get("extra_prompt", ""),
        task=_config.get("task", "transcribe"),
        on_done=_deliver_transcription,
        on_error=lambda err: _broadcast_sync({"type": "error", "message": err}),
        on_status=lambda s: _broadcast_sync({"type": "status", "state": "transcribing", "message": s}),
    )
    t = threading.Thread(target=worker.run, daemon=True)
    t.start()


def _ensure_model_downloaded(model_name: str):
    if is_model_downloaded(model_name):
        return
    _broadcast_sync({"type": "status", "state": "downloading"})
    worker = ModelDownloadWorker(
        model_name=model_name,
        on_done=lambda: _broadcast_sync({"type": "status", "state": "idle"}),
        on_error=lambda err: _broadcast_sync({"type": "error", "message": err}),
        on_progress=lambda pct, speed: _broadcast_sync({"type": "download_progress", "percent": round(pct, 1), "speed_bps": round(speed)}),
    )
    t = threading.Thread(target=worker.run, daemon=True)
    t.start()


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _loop, _config, _hotkey_manager
    _loop = asyncio.get_event_loop()
    _config = load_config()
    set_language(_config.get("ui_language", "fr"))

    _hotkey_manager = _make_hotkey_manager()
    try:
        _hotkey_manager.start()
    except RuntimeError as e:
        print(f"[meetmark] Hotkey indisponible : {e}", file=sys.stderr)

    _ensure_model_downloaded(_config["model"])

    yield

    if _hotkey_manager:
        _hotkey_manager.stop()


app = FastAPI(title="MeetMark", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    connected_clients.append(websocket)
    await _broadcast({"type": "status", "state": "idle"})
    await _broadcast({"type": "config", "data": _config})
    try:
        while True:
            raw = await websocket.receive_text()
            msg = json.loads(raw)
            await _handle_message(msg)
    except WebSocketDisconnect:
        if websocket in connected_clients:
            connected_clients.remove(websocket)


async def _handle_message(msg: dict):
    global _config, _hotkey_manager
    mtype = msg.get("type")

    if mtype == "toggle_recording":
        _on_hotkey()

    elif mtype in ("update_config", "reset_config"):
        # reset_config : retour aux valeurs par défaut (dans la langue d'interface courante)
        if mtype == "reset_config":
            new_data = default_config(_config.get("ui_language", "fr"))
        else:
            new_data = msg.get("data", {})
        hotkey_changed = new_data.get("hotkey") and new_data["hotkey"] != _config.get("hotkey")
        mode_changed = new_data.get("hotkey_mode") and new_data["hotkey_mode"] != _config.get("hotkey_mode")
        model_changed = new_data.get("model") and new_data["model"] != _config.get("model")
        if mtype == "reset_config":
            _config = new_data
        else:
            _config.update(new_data)
        save_config(_config)
        set_language(_config.get("ui_language", "fr"))

        if (hotkey_changed or mode_changed) and _hotkey_manager:
            _hotkey_manager.stop()
            _hotkey_manager = _make_hotkey_manager()
            try:
                _hotkey_manager.start()
            except RuntimeError as e:
                await _broadcast({"type": "error", "message": str(e)})

        if model_changed:
            _ensure_model_downloaded(_config["model"])

        await _broadcast({"type": "config", "data": _config})

    elif mtype == "get_config":
        await _broadcast({"type": "config", "data": _config})


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/config")
async def get_config():
    return _config


@app.post("/config")
async def post_config(data: dict):
    global _config
    _config.update(data)
    save_config(_config)
    return _config


@app.get("/models")
async def get_models():
    return {"models": ["tiny", "base", "small", "medium", "large-v3-turbo", "large-v3"]}


@app.get("/audio-devices")
async def get_audio_devices():
    loop = asyncio.get_event_loop()
    devices = await loop.run_in_executor(None, list_input_devices)
    loopback = await loop.run_in_executor(None, loopback_available)
    return {"devices": devices, "loopback_available": loopback}


@app.get("/history")
async def get_history():
    return {"entries": history.list_entries()}


@app.delete("/history")
async def clear_history():
    history.clear()
    return {"cleared": True}


@app.delete("/history/{entry_id}")
async def delete_history_entry(entry_id: str):
    if not history.delete_entry(entry_id):
        raise HTTPException(status_code=404, detail=tr("entry_not_found"))
    return {"deleted": True}


@app.post("/transcribe-file")
async def transcribe_file_endpoint(
    file: UploadFile = File(...),
    diarize: str = Form("false"),
    language: str = Form("auto"),
    num_speakers: str = Form(""),
):
    global _file_worker
    try:
        num_speakers_int = int(num_speakers) if num_speakers.strip() else None
    except ValueError:
        num_speakers_int = None
    suffix = Path(file.filename).suffix if file.filename else ".audio"
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=suffix)
    try:
        with os.fdopen(tmp_fd, "wb") as f:
            content = await file.read()
            f.write(content)

        done_event = threading.Event()
        result: dict = {}

        def on_done(text: str, md_path: str, md_content: str):
            result["text"] = text
            result["md_path"] = md_path
            result["md_content"] = md_content
            done_event.set()

        def on_error(err: str):
            result["error"] = err
            done_event.set()

        def on_cancelled():
            result["cancelled"] = True
            done_event.set()

        def on_status(msg: str):
            _broadcast_sync({"type": "file_status", "message": msg})

        def on_progress(pct: float):
            _broadcast_sync({"type": "file_progress", "percent": pct})

        _broadcast_sync({"type": "file_status", "message": tr("starting")})

        worker = FileTranscriptionWorker(
            audio_path=tmp_path,
            model_name=_config.get("model", "base"),
            language=language,
            device=_config.get("device", "cpu"),
            compute_type=_config.get("compute_type", "int8"),
            extra_prompt=_config.get("extra_prompt", ""),
            task=_config.get("task", "transcribe"),
            diarize=diarize.lower() == "true",
            num_speakers=num_speakers_int,
            hf_token=_config.get("hf_token") or None,
            on_done=on_done,
            on_error=on_error,
            on_status=on_status,
            on_progress=on_progress,
            on_cancelled=on_cancelled,
        )
        _file_worker = worker

        t = threading.Thread(target=worker.run, daemon=True)
        t.start()

        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, done_event.wait)

    finally:
        _file_worker = None
        try:
            os.unlink(tmp_path)
        except Exception:
            pass

    if result.get("cancelled"):
        _broadcast_sync({"type": "file_status", "message": tr("transcription_cancelled")})
        raise HTTPException(status_code=499, detail=tr("transcription_cancelled"))

    if "error" in result:
        _broadcast_sync({"type": "file_status", "message": tr("error_prefix", error=result["error"])})
        raise HTTPException(status_code=500, detail=result["error"])

    md_id = Path(result["md_path"]).stem
    _broadcast_sync({"type": "file_transcription_done", "markdown_id": md_id})

    return {
        "text": result["text"],
        "markdown_id": md_id,
        "content": result["md_content"],
        "path": result["md_path"],
    }


@app.post("/transcribe-file/cancel")
async def cancel_transcribe_file():
    if _file_worker is not None:
        _file_worker.cancel()
        return {"status": "cancelling"}
    return {"status": "no_active_transcription"}


@app.get("/ollama/models")
async def ollama_models():
    url = _config.get("ollama_url", "http://127.0.0.1:11434")
    loop = asyncio.get_event_loop()
    models = await loop.run_in_executor(None, list_ollama_models, url)
    return {"available": models is not None, "models": models or []}


@app.post("/summarize")
async def summarize_endpoint(data: dict):
    text = (data.get("text") or "").strip()
    template_id = data.get("template_id") or ""
    if not text:
        raise HTTPException(status_code=400, detail=tr("missing_text"))

    templates = _config.get("report_templates", [])
    template = next((t for t in templates if t.get("id") == template_id), None)
    if template is None:
        raise HTTPException(status_code=400, detail=tr("unknown_report_type"))

    done_event = threading.Event()
    result: dict = {}

    def on_done(summary: str):
        result["text"] = summary
        done_event.set()

    def on_error(err: str):
        result["error"] = err
        done_event.set()

    def on_chunk(chunk: str):
        _broadcast_sync({"type": "summary_chunk", "text": chunk})

    if _config.get("summary_engine", "ollama") == "cli":
        command = (_config.get("summary_cli_command") or "").strip()
        if not command:
            raise HTTPException(status_code=400, detail=tr("no_cli_command"))
        _broadcast_sync({"type": "status", "state": "summarizing"})
        worker = CliSummaryWorker(
            text=text,
            prompt=template.get("prompt", ""),
            command=command,
            on_chunk=on_chunk,
            on_done=on_done,
            on_error=on_error,
        )
    else:
        _broadcast_sync({"type": "status", "state": "summarizing"})
        worker = SummaryWorker(
            text=text,
            prompt=template.get("prompt", ""),
            model=_config.get("summary_model", "gemma3n:latest"),
            ollama_url=_config.get("ollama_url", "http://127.0.0.1:11434"),
            on_chunk=on_chunk,
            on_done=on_done,
            on_error=on_error,
        )

    t = threading.Thread(target=worker.run, daemon=True)
    t.start()

    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, done_event.wait)

    if "error" in result:
        _broadcast_sync({"type": "status", "state": "error", "message": result["error"]})
        raise HTTPException(status_code=500, detail=result["error"])

    _broadcast_sync({"type": "status", "state": "idle"})
    return {"text": result["text"]}


@app.get("/transcriptions")
async def list_transcriptions_endpoint():
    return {"transcriptions": list_transcriptions()}


@app.get("/transcriptions/search")
async def search_transcriptions_endpoint(q: str = ""):
    return {"results": search_transcriptions(q)}


@app.get("/transcriptions/{transcription_id}/export/{fmt}")
async def export_transcription_endpoint(transcription_id: str, fmt: str):
    if fmt not in EXPORT_FORMATS:
        raise HTTPException(status_code=400, detail=tr("unknown_format", fmt=fmt))
    result = export_transcription(transcription_id, fmt)
    if result is None:
        raise HTTPException(status_code=404, detail=tr("transcription_not_found"))
    # Les en-têtes HTTP sont encodés en latin-1 : on ne garde que l'ASCII
    ascii_filename = result["filename"].encode("ascii", "replace").decode("ascii").replace('"', "_")
    return Response(
        content=result["content"],
        media_type=f"{result['media_type']}; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{ascii_filename}"'},
    )


@app.get("/transcriptions/{transcription_id}")
async def get_transcription_endpoint(transcription_id: str):
    data = get_transcription(transcription_id)
    if data is None:
        raise HTTPException(status_code=404, detail=tr("transcription_not_found"))
    return data


@app.post("/transcriptions/{transcription_id}/speaker")
async def rename_speaker_endpoint(transcription_id: str, data: dict):
    old = (data.get("old") or "").strip()
    new = (data.get("new") or "").strip()
    if not old or not new:
        raise HTTPException(status_code=400, detail=tr("missing_labels"))
    try:
        result = rename_speaker(transcription_id, old, new)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if result is None:
        raise HTTPException(status_code=404, detail=tr("transcription_not_found"))
    return result


@app.post("/transcriptions/{transcription_id}/rename")
async def rename_transcription_endpoint(transcription_id: str, data: dict):
    new_name = (data.get("name") or "").strip()
    if not new_name:
        raise HTTPException(status_code=400, detail=tr("missing_name"))
    try:
        result = rename_transcription(transcription_id, new_name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except FileExistsError as e:
        raise HTTPException(status_code=409, detail=str(e))
    if result is None:
        raise HTTPException(status_code=404, detail=tr("transcription_not_found"))
    return result


@app.delete("/transcriptions/{transcription_id}")
async def delete_transcription_endpoint(transcription_id: str):
    ok = delete_transcription(transcription_id)
    if not ok:
        raise HTTPException(status_code=404, detail=tr("transcription_not_found"))
    return {"deleted": True}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8765, log_level="info")
