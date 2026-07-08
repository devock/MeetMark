import os
from pathlib import Path
from typing import Callable
from faster_whisper import WhisperModel
import numpy as np

from src.config import CONFIG_DIR
from src.i18n import tr

MODELS_DIR = CONFIG_DIR / "models"
_HF_REPO_PREFIX = "Systran/faster-whisper-"
_HF_REPO_OVERRIDES = {
    "large-v3-turbo": "deepdml/faster-whisper-large-v3-turbo-ct2",
}


def _hf_repo(model_name: str) -> str:
    return _HF_REPO_OVERRIDES.get(model_name, f"{_HF_REPO_PREFIX}{model_name}")

_loaded_model: WhisperModel | None = None
_loaded_model_key: tuple | None = None
_resolved_auto: tuple[str, str] | None = None


def _register_gpu_dlls():
    """Rend visibles les DLL cuBLAS/cuDNN installées via pip (Windows)."""
    try:
        import importlib.util
        spec = importlib.util.find_spec("nvidia")
        if not spec or not spec.submodule_search_locations:
            return
        for loc in spec.submodule_search_locations:
            for bin_dir in Path(loc).glob("*/bin"):
                os.add_dll_directory(str(bin_dir))
                # CTranslate2 charge cuBLAS/cuDNN en différé via le PATH
                os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")
    except Exception:
        pass


def resolve_device(device: str, compute_type: str) -> tuple[str, str]:
    """Résout le mode "auto" : GPU NVIDIA si disponible, sinon CPU."""
    global _resolved_auto
    if device != "auto":
        return device, compute_type
    if _resolved_auto is None:
        has_cuda = False
        try:
            _register_gpu_dlls()
            import ctranslate2
            has_cuda = ctranslate2.get_cuda_device_count() > 0
        except Exception:
            has_cuda = False
        _resolved_auto = ("cuda", "float16") if has_cuda else ("cpu", "int8")
        print(f"[meetmark] Device auto : {_resolved_auto[0]} ({_resolved_auto[1]})")
    return _resolved_auto


def get_model_path(model_name: str) -> Path:
    return MODELS_DIR / model_name


def is_model_downloaded(model_name: str) -> bool:
    return (get_model_path(model_name) / "model.bin").exists()


def _get_model(model_name: str, device: str, compute_type: str) -> WhisperModel:
    global _loaded_model, _loaded_model_key
    device, compute_type = resolve_device(device, compute_type)
    key = (model_name, device, compute_type)
    if key != _loaded_model_key:
        local = get_model_path(model_name)
        source = str(local) if is_model_downloaded(model_name) else _hf_repo(model_name)
        try:
            _loaded_model = WhisperModel(source, device=device, compute_type=compute_type)
        except Exception:
            if device != "cpu":
                # Repli CPU si l'init GPU échoue (drivers/DLL manquants)
                _loaded_model = WhisperModel(source, device="cpu", compute_type="int8")
                key = (model_name, "cpu", "int8")
            else:
                raise
        _loaded_model_key = key
    return _loaded_model


class ModelDownloadWorker:
    def __init__(
        self,
        model_name: str,
        on_done: Callable,
        on_error: Callable[..., None],
        on_progress: Callable[[float, float], None],
    ):
        self.model_name = model_name
        self.on_done = on_done
        self.on_error = on_error
        self.on_progress = on_progress  # (percent: float, speed_bps: float)

    def run(self):
        import time
        import urllib.request
        from huggingface_hub import list_repo_files

        try:
            repo_id = _hf_repo(self.model_name)
            dest_dir = get_model_path(self.model_name)
            dest_dir.mkdir(parents=True, exist_ok=True)
            base_url = f"https://huggingface.co/{repo_id}/resolve/main"

            files = list(list_repo_files(repo_id))

            # HEAD requests pour connaître la taille totale avant de commencer
            file_sizes: dict[str, int] = {}
            for filename in files:
                try:
                    req = urllib.request.Request(f"{base_url}/{filename}", method="HEAD")
                    with urllib.request.urlopen(req, timeout=10) as r:
                        file_sizes[filename] = int(r.headers.get("Content-Length", 0))
                except Exception:
                    file_sizes[filename] = 0
            total_bytes = sum(file_sizes.values()) or 1

            downloaded_bytes = 0
            start_time = time.monotonic()
            last_report = 0.0

            for filename in files:
                dest = dest_dir / filename
                expected_size = file_sizes.get(filename, 0)

                if dest.exists() and dest.stat().st_size == expected_size and expected_size > 0:
                    downloaded_bytes += expected_size
                    continue

                dest.parent.mkdir(parents=True, exist_ok=True)
                tmp = dest.with_suffix(dest.suffix + ".tmp")

                with urllib.request.urlopen(f"{base_url}/{filename}", timeout=60) as r:
                    with open(tmp, "wb") as f:
                        while True:
                            chunk = r.read(65536)
                            if not chunk:
                                break
                            f.write(chunk)
                            downloaded_bytes += len(chunk)

                            now = time.monotonic()
                            if now - last_report >= 0.2:
                                elapsed = now - start_time
                                speed = downloaded_bytes / elapsed if elapsed > 0 else 0
                                pct = downloaded_bytes / total_bytes * 100
                                self.on_progress(min(pct, 100.0), speed)
                                last_report = now

                tmp.rename(dest)

            self.on_progress(100.0, 0.0)
            self.on_done()
        except Exception as exc:
            self.on_error(str(exc))


class TranscriptionWorker:
    def __init__(
        self,
        audio_data: np.ndarray,
        model_name: str = "base",
        language: str | None = None,
        device: str = "cpu",
        compute_type: str = "int8",
        extra_prompt: str = "",
        task: str = "transcribe",
        on_done: Callable | None = None,
        on_error: Callable | None = None,
        on_status: Callable | None = None,
    ):
        self.audio_data = audio_data
        self.model_name = model_name
        self.language = None if language in (None, "auto") else language
        self.device = device
        self.compute_type = compute_type
        self.extra_prompt = extra_prompt.strip()
        self.task = task if task in ("transcribe", "translate") else "transcribe"
        self.on_done = on_done
        self.on_error = on_error
        self.on_status = on_status

    def run(self) -> None:
        try:
            if self.on_status:
                self.on_status(tr("loading_model"))
            model = _get_model(self.model_name, self.device, self.compute_type)
            if self.on_status:
                self.on_status(tr("transcribing"))
            segments, _ = model.transcribe(
                self.audio_data,
                language=self.language,
                task=self.task,
                beam_size=5,
                vad_filter=True,
                initial_prompt=self.extra_prompt or None,
            )
            text = " ".join(seg.text.strip() for seg in segments).strip()
            if self.on_done:
                self.on_done(text)
        except Exception as exc:
            if self.on_error:
                self.on_error(str(exc))
