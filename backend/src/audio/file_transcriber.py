import json
import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from src.config import TRANSCRIPTIONS_DIR
from src.i18n import tr
from src.audio.transcriber import _get_model


def _get_transcriptions_dir() -> Path:
    TRANSCRIPTIONS_DIR.mkdir(parents=True, exist_ok=True)
    return TRANSCRIPTIONS_DIR


def _safe_filename(name: str) -> str:
    return re.sub(r"[^\w\-_.]", "_", name)


def _fmt_time(seconds: float) -> str:
    mins = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{mins:02d}:{secs:02d}"


class TranscriptionCancelled(Exception):
    """Levée en interne lorsque l'annulation est demandée."""


class FileTranscriptionWorker:
    def __init__(
        self,
        audio_path: str,
        model_name: str,
        language: str = "auto",
        device: str = "cpu",
        compute_type: str = "int8",
        extra_prompt: str = "",
        task: str = "transcribe",
        diarize: bool = False,
        num_speakers: Optional[int] = None,
        hf_token: Optional[str] = None,
        on_done: Optional[Callable] = None,
        on_error: Optional[Callable] = None,
        on_status: Optional[Callable] = None,
        on_progress: Optional[Callable] = None,
        on_cancelled: Optional[Callable] = None,
    ):
        self.audio_path = audio_path
        self.model_name = model_name
        self.language = None if language in (None, "auto") else language
        self.device = device
        self.compute_type = compute_type
        self.extra_prompt = extra_prompt.strip()
        self.task = task if task in ("transcribe", "translate") else "transcribe"
        self.diarize = diarize
        self.num_speakers = num_speakers
        self.hf_token = hf_token
        self.on_done = on_done
        self.on_error = on_error
        self.on_status = on_status
        self.on_progress = on_progress
        self.on_cancelled = on_cancelled
        self._cancel_event = threading.Event()

    def cancel(self):
        """Demande l'arrêt de la transcription (pris en compte au prochain point de contrôle)."""
        self._cancel_event.set()

    def _check_cancel(self):
        if self._cancel_event.is_set():
            raise TranscriptionCancelled()

    def run(self):
        try:
            self._run()
        except TranscriptionCancelled:
            if self.on_cancelled:
                self.on_cancelled()
        except Exception as e:
            if self.on_error:
                self.on_error(str(e))

    def _run(self):
        audio_filename = Path(self.audio_path).name

        if self.on_status:
            self.on_status(tr("loading_model"))

        model = _get_model(self.model_name, self.device, self.compute_type)
        self._check_cancel()

        if self.on_status:
            self.on_status(tr("transcribing"))

        segments_iter, info = model.transcribe(
            self.audio_path,
            language=self.language,
            task=self.task,
            beam_size=5,
            vad_filter=True,
            initial_prompt=self.extra_prompt or None,
            word_timestamps=self.diarize,
        )

        duration = getattr(info, "duration", 0)
        segments_list = []
        for segment in segments_iter:
            self._check_cancel()
            segments_list.append(segment)
            if self.on_progress and duration > 0:
                pct = min(segment.end / duration * 100, 100)
                self.on_progress(round(pct, 1))
        detected_language = getattr(info, "language", self.language or "auto")

        diarization_segments = None
        if self.diarize:
            self._check_cancel()
            if self.on_status:
                self.on_status(tr("diarizing"))
            diarization_segments = self._run_diarization()

        self._check_cancel()
        if self.on_status:
            self.on_status(tr("saving"))

        md_content = self._build_markdown(
            audio_filename=audio_filename,
            duration=duration,
            detected_language=detected_language,
            whisper_segments=segments_list,
            diarization_segments=diarization_segments,
        )

        transcriptions_dir = _get_transcriptions_dir()
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        safe_name = _safe_filename(Path(self.audio_path).stem)
        md_filename = f"{timestamp}_{safe_name}.md"
        md_path = transcriptions_dir / md_filename
        md_path.write_text(md_content, encoding="utf-8")

        # Sidecar JSON : segments horodatés exacts, utilisés par les exports SRT/VTT
        if diarization_segments:
            segments_payload = [
                {"start": c["start"], "end": c["end"], "speaker": c["speaker"], "text": c["text"]}
                for c in self._speaker_chunks(segments_list, diarization_segments)
            ]
        else:
            segments_payload = [
                {"start": seg.start, "end": seg.end, "text": seg.text.strip()}
                for seg in segments_list
            ]
        sidecar = md_path.with_suffix(".json")
        sidecar.write_text(
            json.dumps(
                {
                    "language": detected_language,
                    "duration": duration,
                    "diarized": bool(diarization_segments),
                    "segments": segments_payload,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        plain_text = self._segments_to_plain(segments_list, diarization_segments)

        if self.on_done:
            self.on_done(plain_text, str(md_path), md_content)

    def _run_diarization(self) -> list:
        try:
            # Compatibilité torchaudio 2.x — ces fonctions ont été supprimées
            import torchaudio
            if not hasattr(torchaudio, "set_audio_backend"):
                torchaudio.set_audio_backend = lambda *a, **kw: None
            if not hasattr(torchaudio, "list_audio_backends"):
                torchaudio.list_audio_backends = lambda: ["soundfile"]
            from pyannote.audio import Pipeline
        except ImportError:
            raise RuntimeError(tr("pyannote_missing"))

        if not self.hf_token:
            raise RuntimeError(tr("hf_token_required"))

        # community-1 (pyannote 4) : meilleure gestion des chevauchements et
        # piste "exclusive" conçue pour l'alignement avec une transcription.
        # Repli sur 3.1 si le modèle n'est pas accessible (conditions HF non
        # acceptées) ou si pyannote 3.x est installé.
        pipeline = None
        try:
            pipeline = Pipeline.from_pretrained(
                "pyannote/speaker-diarization-community-1",
                token=self.hf_token,
            )
        except TypeError:
            pass  # pyannote 3.x : `token` inconnu
        except Exception:
            pass  # modèle inaccessible
        if pipeline is None:
            try:
                pipeline = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-3.1",
                    token=self.hf_token,
                )
            except TypeError:
                pipeline = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-3.1",
                    use_auth_token=self.hf_token,
                )

        # Décodage via PyAV pour éviter la dépendance torchcodec/FFmpeg système
        import av
        import numpy as np
        import torch

        if self.device != "cpu" and torch.cuda.is_available():
            pipeline.to(torch.device("cuda"))

        container = av.open(self.audio_path)
        resampler = av.AudioResampler(format="fltp", layout="mono", rate=16000)
        chunks = []
        for frame in container.decode(audio=0):
            for rf in resampler.resample(frame):
                chunks.append(rf.to_ndarray())
        container.close()

        waveform = torch.tensor(np.concatenate(chunks, axis=1))  # (1, time)
        audio_input = {"waveform": waveform, "sample_rate": 16000}

        kwargs = {}
        if self.num_speakers:
            kwargs["num_speakers"] = self.num_speakers

        # Hook pyannote : appelé à chaque étape (segmentation, embeddings…)
        # avec completed/total — on le relie à la barre de progression.
        last_step = {"name": None}

        def hook(step_name, step_artifact, file=None, total=None, completed=None):
            # Point de contrôle d'annulation : l'exception remonte à travers
            # le pipeline pyannote jusqu'à run().
            self._check_cancel()
            if step_name != last_step["name"]:
                last_step["name"] = step_name
                if self.on_status:
                    label = tr(f"step_{step_name}")
                    if label == f"step_{step_name}":
                        label = step_name
                    self.on_status(tr("diarizing_step", step=label))
            if completed is not None and total:
                if self.on_progress:
                    self.on_progress(round(completed / total * 100, 1))

        result = pipeline(audio_input, hook=hook, **kwargs)
        # pyannote 4.x retourne un DiarizeOutput, 3.x retourne directement
        # l'Annotation. La piste "exclusive" (community-1) résout les
        # chevauchements de voix, idéale pour aligner avec la transcription.
        diarization = (
            getattr(result, "exclusive_speaker_diarization", None)
            or getattr(result, "speaker_diarization", None)
            or result
        )
        segments = []
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            segments.append({"start": turn.start, "end": turn.end, "speaker": speaker})
        return segments

    def _speaker_for_span(self, start: float, end: float, diarization_segments: list) -> Optional[str]:
        """Locuteur dont le segment recouvre le plus l'intervalle [start, end].

        Le recouvrement évite qu'un micro-segment de diarisation (0,1 s en
        frontière de tour de parole) capture un mot entier. À défaut de
        recouvrement, on prend le locuteur le plus proche.
        """
        best = None
        best_overlap = 0.0
        nearest = None
        nearest_dist = None
        for seg in diarization_segments:
            overlap = min(end, seg["end"]) - max(start, seg["start"])
            if overlap > best_overlap:
                best_overlap = overlap
                best = seg["speaker"]
            dist = max(seg["start"] - end, start - seg["end"], 0.0)
            if nearest_dist is None or dist < nearest_dist:
                nearest_dist = dist
                nearest = seg["speaker"]
        return best or nearest

    def _speaker_chunks(self, whisper_segments: list, diarization_segments: list) -> list:
        """Découpe la transcription en blocs consécutifs par locuteur.

        L'attribution se fait mot par mot (les segments Whisper peuvent
        englober plusieurs tours de parole), puis est lissée par phrase :
        une phrase entière reçoit le locuteur majoritaire en durée, car les
        timestamps Whisper et les frontières pyannote divergent de quelques
        dixièmes de seconde en début de phrase.
        """
        # 1. Mots recollés (« Est » + « -ce ») et attribués par recouvrement
        assigned: list[dict] = []
        for seg in whisper_segments:
            words = getattr(seg, "words", None)
            if words:
                merged: list[dict] = []
                for w in words:
                    if merged and not w.word.startswith(" "):
                        merged[-1]["text"] += w.word
                        merged[-1]["end"] = w.end
                    else:
                        merged.append({"start": w.start, "end": w.end, "text": w.word})
                for w in merged:
                    w["speaker"] = self._speaker_for_span(w["start"], w["end"], diarization_segments) or "INCONNU"
                    assigned.append(w)
            else:
                assigned.append({
                    "start": seg.start,
                    "end": seg.end,
                    "text": " " + seg.text.strip(),
                    "speaker": self._speaker_for_span(seg.start, seg.end, diarization_segments) or "INCONNU",
                })

        # 2. Lissage : chaque phrase reçoit son locuteur majoritaire en durée
        sentence: list[dict] = []

        def smooth(sent: list[dict]):
            durations: dict[str, float] = {}
            for w in sent:
                durations[w["speaker"]] = durations.get(w["speaker"], 0.0) + (w["end"] - w["start"])
            majority = max(durations, key=durations.get)
            for w in sent:
                w["speaker"] = majority

        for w in assigned:
            sentence.append(w)
            if w["text"].strip().endswith(("?", "!", ".", "…")):
                smooth(sentence)
                sentence = []
        if sentence:
            smooth(sentence)

        # 3. Regroupement des mots consécutifs du même locuteur
        chunks: list[dict] = []
        for w in assigned:
            if not w["text"].strip():
                continue
            if chunks and chunks[-1]["speaker"] == w["speaker"]:
                chunks[-1]["parts"].append(w["text"])
                chunks[-1]["end"] = w["end"]
            else:
                chunks.append({"speaker": w["speaker"], "start": w["start"], "end": w["end"], "parts": [w["text"]]})

        for c in chunks:
            c["text"] = "".join(c.pop("parts")).strip()
        return chunks

    def _build_markdown(
        self,
        audio_filename: str,
        duration: float,
        detected_language: str,
        whisper_segments: list,
        diarization_segments: Optional[list],
    ) -> str:
        now = datetime.now().strftime("%d/%m/%Y %H:%M")
        lines = [
            f"# {tr('md_title', name=audio_filename)}",
            "",
            f"**{tr('md_date')}** {now}  ",
            f"**{tr('md_duration')}** {_fmt_time(duration)}  ",
            f"**{tr('md_language')}** {detected_language}  ",
            f"**{tr('md_diarization')}** {tr('md_yes') if diarization_segments else tr('md_no')}  ",
            "",
            "---",
            "",
        ]

        if diarization_segments:
            lines += self._build_diarized_content(whisper_segments, diarization_segments)
        else:
            lines.append(f"## {tr('md_section')}")
            lines.append("")
            for seg in whisper_segments:
                lines.append(f"`{_fmt_time(seg.start)}` {seg.text.strip()}")
                lines.append("")

        return "\n".join(lines)

    def _build_diarized_content(self, whisper_segments: list, diarization_segments: list) -> list:
        lines = [f"## {tr('md_section')}", ""]
        for chunk in self._speaker_chunks(whisper_segments, diarization_segments):
            lines.append(f"**{chunk['speaker']}** `{_fmt_time(chunk['start'])}`")
            lines.append("")
            lines.append(chunk["text"])
            lines.append("")
        return lines

    def _segments_to_plain(self, whisper_segments: list, diarization_segments: Optional[list]) -> str:
        if not diarization_segments:
            return " ".join(seg.text.strip() for seg in whisper_segments).strip()

        parts = [
            f"[{chunk['speaker']}] {chunk['text']}"
            for chunk in self._speaker_chunks(whisper_segments, diarization_segments)
        ]
        return "\n\n".join(parts)


SPEAKER_LINE_RE = re.compile(r"^\*\*(.+?)\*\*(?= `)", re.MULTILINE)


def _extract_speakers(content: str) -> list:
    speakers = []
    for m in SPEAKER_LINE_RE.finditer(content):
        label = m.group(1)
        if label not in speakers:
            speakers.append(label)
    return speakers


def list_transcriptions() -> list:
    d = _get_transcriptions_dir()
    files = sorted(d.glob("*.md"), reverse=True)
    results = []
    for f in files:
        stat = f.stat()
        content = f.read_text(encoding="utf-8")
        first_line = content.splitlines()[0] if content else ""
        title = first_line.lstrip("# ").strip() if first_line.startswith("#") else f.stem
        results.append({
            "id": f.stem,
            "filename": f.name,
            "title": title,
            "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
        })
    return results


def get_transcription(transcription_id: str) -> Optional[dict]:
    d = _get_transcriptions_dir()
    f = d / f"{transcription_id}.md"
    if not f.exists():
        return None
    content = f.read_text(encoding="utf-8")
    first_line = content.splitlines()[0] if content else ""
    title = first_line.lstrip("# ").strip() if first_line.startswith("#") else f.stem
    return {
        "id": f.stem,
        "filename": f.name,
        "title": title,
        "content": content,
        "path": str(f),
        "speakers": _extract_speakers(content),
        "modified": datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
    }


def rename_speaker(transcription_id: str, old_label: str, new_label: str) -> Optional[dict]:
    d = _get_transcriptions_dir()
    f = d / f"{transcription_id}.md"
    if not f.exists():
        return None
    # Interdit les caractères qui casseraient le balisage **label** `time`
    new_label = new_label.strip().replace("*", "").replace("`", "")
    if not new_label:
        raise ValueError(tr("invalid_label"))
    content = f.read_text(encoding="utf-8")
    content = content.replace(f"**{old_label}**", f"**{new_label}**")
    f.write_text(content, encoding="utf-8")

    # Répercute le renommage dans le sidecar JSON (exports SRT/VTT)
    sidecar = f.with_suffix(".json")
    if sidecar.exists():
        try:
            data = json.loads(sidecar.read_text(encoding="utf-8"))
            for seg in data.get("segments", []):
                if seg.get("speaker") == old_label:
                    seg["speaker"] = new_label
            sidecar.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except (json.JSONDecodeError, OSError):
            pass

    return get_transcription(transcription_id)


def rename_transcription(transcription_id: str, new_name: str) -> Optional[dict]:
    d = _get_transcriptions_dir()
    f = d / f"{transcription_id}.md"
    if not f.exists():
        return None
    new_name = new_name.strip()
    if new_name.lower().endswith(".md"):
        new_name = new_name[:-3]
    # Caractères interdits dans un nom de fichier Windows
    new_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", new_name).strip(" .")
    if not new_name:
        raise ValueError(tr("invalid_filename"))
    target = d / f"{new_name}.md"
    if target == f:
        return get_transcription(transcription_id)
    if target.exists():
        raise FileExistsError(tr("file_already_exists"))
    f.rename(target)

    sidecar = f.with_suffix(".json")
    if sidecar.exists():
        sidecar.rename(target.with_suffix(".json"))

    # Met à jour le titre (première ligne) pour que l'historique reflète le nouveau nom
    content = target.read_text(encoding="utf-8")
    lines = content.splitlines()
    if lines and lines[0].startswith("#"):
        lines[0] = f"# {tr('md_title', name=new_name)}"
        target.write_text("\n".join(lines), encoding="utf-8")

    return get_transcription(new_name)


def delete_transcription(transcription_id: str) -> bool:
    d = _get_transcriptions_dir()
    f = d / f"{transcription_id}.md"
    if f.exists():
        f.unlink()
        sidecar = f.with_suffix(".json")
        if sidecar.exists():
            sidecar.unlink()
        return True
    return False
