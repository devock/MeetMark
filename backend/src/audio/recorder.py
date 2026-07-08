import threading
from typing import Callable, Optional

import sounddevice as sd
import numpy as np

from src.i18n import tr

SAMPLE_RATE = 16000


def list_input_devices() -> list[str]:
    """Noms des périphériques d'entrée disponibles (dédoublonnés)."""
    names: list[str] = []
    try:
        for dev in sd.query_devices():
            if dev.get("max_input_channels", 0) > 0:
                name = dev["name"].strip()
                if name and name not in names:
                    names.append(name)
    except Exception:
        pass
    return names


def _resolve_input_device(name: str) -> Optional[int]:
    """Index sounddevice du périphérique dont le nom correspond, sinon None (défaut)."""
    if not name:
        return None
    devices = sd.query_devices()
    for idx, dev in enumerate(devices):
        if dev.get("max_input_channels", 0) > 0 and dev["name"].strip() == name:
            return idx
    for idx, dev in enumerate(devices):
        if dev.get("max_input_channels", 0) > 0 and name.lower() in dev["name"].lower():
            return idx
    return None


def loopback_available() -> bool:
    """La capture de l'audio système (haut-parleurs) est-elle possible ?"""
    try:
        import soundcard as sc
        spk = sc.default_speaker()
        return sc.get_microphone(spk.name, include_loopback=True) is not None
    except Exception:
        return False


class _SystemAudioCapture:
    """Capture l'audio système (loopback WASAPI / moniteur PulseAudio) via soundcard."""

    def __init__(self, sample_rate: int, on_level: Callable[[float], None] | None = None):
        self.sample_rate = sample_rate
        self._on_level = on_level
        self._frames: list[np.ndarray] = []
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._error: str | None = None

    def start(self):
        self._frames = []
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        try:
            import soundcard as sc
            spk = sc.default_speaker()
            mic = sc.get_microphone(spk.name, include_loopback=True)
            block = max(1, self.sample_rate // 10)  # blocs de 100 ms
            with mic.recorder(samplerate=self.sample_rate, channels=1) as rec:
                while not self._stop.is_set():
                    data = rec.record(numframes=block)
                    self._frames.append(np.asarray(data, dtype="float32").reshape(-1))
                    if self._on_level is not None:
                        rms = float(np.sqrt(np.mean(np.square(data))))
                        self._on_level(rms)
        except Exception as e:
            self._error = str(e)

    def stop(self) -> np.ndarray:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None
        if self._error:
            raise RuntimeError(tr("system_capture_failed", error=self._error))
        if self._frames:
            return np.concatenate(self._frames)
        return np.zeros(0, dtype="float32")


class AudioRecorder:
    """Capture micro et/ou audio système.

    `capture_source` : "mic" (défaut), "system" (audio des haut-parleurs)
    ou "both" (mixage des deux — réunions en visio).
    """

    def __init__(self, sample_rate: int = SAMPLE_RATE, on_level: Callable[[float], None] | None = None):
        self.sample_rate = sample_rate
        self._on_level = on_level
        self._frames: list[np.ndarray] = []
        self._stream: sd.InputStream | None = None
        self._system: _SystemAudioCapture | None = None

    def start(self, input_device: str = "", capture_source: str = "mic") -> None:
        self._frames = []

        if capture_source in ("mic", "both"):
            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=1,
                dtype="float32",
                device=_resolve_input_device(input_device),
                callback=self._callback,
            )
            self._stream.start()

        if capture_source in ("system", "both"):
            # En mode "both", le VU-mètre suit le micro : un seul émetteur de niveau
            on_level = self._on_level if capture_source == "system" else None
            self._system = _SystemAudioCapture(self.sample_rate, on_level=on_level)
            self._system.start()

    def _callback(self, indata: np.ndarray, frames: int, time, status) -> None:
        self._frames.append(indata.copy())
        if self._on_level is not None:
            rms = float(np.sqrt(np.mean(np.square(indata))))
            self._on_level(rms)

    def stop(self) -> np.ndarray:
        mic_audio = np.zeros(0, dtype="float32")
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
            if self._frames:
                mic_audio = np.concatenate(self._frames, axis=0).flatten()

        system_audio = np.zeros(0, dtype="float32")
        if self._system:
            system, self._system = self._system, None
            system_audio = system.stop()

        if len(mic_audio) == 0:
            return system_audio
        if len(system_audio) == 0:
            return mic_audio

        # Mixage : aligne les longueurs puis additionne en évitant l'écrêtage
        n = max(len(mic_audio), len(system_audio))
        mixed = np.zeros(n, dtype="float32")
        mixed[: len(mic_audio)] += mic_audio
        mixed[: len(system_audio)] += system_audio
        peak = float(np.max(np.abs(mixed))) if n else 0.0
        if peak > 1.0:
            mixed /= peak
        return mixed
