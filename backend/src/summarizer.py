import json
import subprocess
import threading
import urllib.error
import urllib.request
from typing import Callable

from src.i18n import tr


def _build_content(prompt: str, text: str) -> str:
    return f"{prompt}\n\n---\n\nTranscript:\n\n{text}"


def list_ollama_models(ollama_url: str) -> list[str] | None:
    """Retourne les noms des modèles installés, ou None si Ollama est injoignable."""
    try:
        with urllib.request.urlopen(f"{ollama_url.rstrip('/')}/api/tags", timeout=5) as resp:
            data = json.load(resp)
        return [m["name"] for m in data.get("models", [])]
    except Exception:
        return None


def post_process_text(text: str, prompt: str, model: str, ollama_url: str, timeout: int = 300) -> str:
    """Reformule/corrige un texte dicté via Ollama (appel bloquant, sans streaming).

    Lève une exception si Ollama est injoignable ou renvoie une erreur.
    """
    content = f"{prompt}\n\n---\n\n{text}"
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": content}],
        "stream": False,
        "options": {"temperature": 0.2, "num_ctx": 8192},
    }
    req = urllib.request.Request(
        f"{ollama_url.rstrip('/')}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.load(resp)
    if data.get("error"):
        raise RuntimeError(data["error"])
    result = (data.get("message", {}).get("content") or "").strip()
    return result or text


class SummaryWorker:
    """Génère un compte rendu via l'API Ollama (streaming NDJSON)."""

    def __init__(
        self,
        text: str,
        prompt: str,
        model: str,
        ollama_url: str,
        on_chunk: Callable[[str], None],
        on_done: Callable[[str], None],
        on_error: Callable[[str], None],
    ):
        self._text = text
        self._prompt = prompt
        self._model = model
        self._ollama_url = ollama_url.rstrip("/")
        self._on_chunk = on_chunk
        self._on_done = on_done
        self._on_error = on_error

    def run(self):
        content = _build_content(self._prompt, self._text)
        payload = {
            "model": self._model,
            "messages": [{"role": "user", "content": content}],
            "stream": True,
            "options": {
                "temperature": 0.3,
                # Transcriptions longues : évite la troncature du contexte par défaut d'Ollama
                "num_ctx": 16384,
            },
        }
        req = urllib.request.Request(
            f"{self._ollama_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            parts: list[str] = []
            with urllib.request.urlopen(req, timeout=600) as resp:
                for line in resp:
                    if not line.strip():
                        continue
                    data = json.loads(line)
                    if data.get("error"):
                        self._on_error(data["error"])
                        return
                    chunk = data.get("message", {}).get("content", "")
                    if chunk:
                        parts.append(chunk)
                        self._on_chunk(chunk)
                    if data.get("done"):
                        break
            self._on_done("".join(parts))
        except urllib.error.HTTPError as e:
            try:
                detail = json.load(e).get("error", str(e))
            except Exception:
                detail = str(e)
            self._on_error(tr("ollama_error", error=detail))
        except urllib.error.URLError as e:
            self._on_error(tr("ollama_unreachable", reason=e.reason, url=self._ollama_url))
        except Exception as e:
            self._on_error(str(e))


class CliSummaryWorker:
    """Génère un compte rendu en exécutant une commande système (claude, copilot…).

    Le prompt complet est envoyé sur l'entrée standard de la commande ;
    sa sortie standard constitue le compte rendu (diffusée en streaming).
    """

    def __init__(
        self,
        text: str,
        prompt: str,
        command: str,
        on_chunk: Callable[[str], None],
        on_done: Callable[[str], None],
        on_error: Callable[[str], None],
    ):
        self._text = text
        self._prompt = prompt
        self._command = command
        self._on_chunk = on_chunk
        self._on_done = on_done
        self._on_error = on_error

    def run(self):
        content = _build_content(self._prompt, self._text)
        try:
            proc = subprocess.Popen(
                self._command,
                shell=True,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
        except Exception as e:
            self._on_error(tr("cli_launch_failed", command=self._command, error=e))
            return

        # stdin et stderr sur des threads séparés pour éviter tout blocage
        # si la commande écrit beaucoup avant d'avoir fini de lire l'entrée.
        def feed_stdin():
            try:
                proc.stdin.write(content)
                proc.stdin.close()
            except Exception:
                pass

        stderr_parts: list[str] = []

        def drain_stderr():
            try:
                stderr_parts.append(proc.stderr.read())
            except Exception:
                pass

        threading.Thread(target=feed_stdin, daemon=True).start()
        threading.Thread(target=drain_stderr, daemon=True).start()

        parts: list[str] = []
        try:
            while True:
                chunk = proc.stdout.read(256)
                if not chunk:
                    break
                parts.append(chunk)
                self._on_chunk(chunk)
            rc = proc.wait(timeout=600)
        except subprocess.TimeoutExpired:
            proc.kill()
            self._on_error(tr("cli_timeout"))
            return
        except Exception as e:
            proc.kill()
            self._on_error(str(e))
            return

        if rc != 0:
            detail = "".join(stderr_parts).strip() or tr("cli_exit_code", code=rc)
            self._on_error(tr("cli_failed", command=self._command, detail=detail))
            return

        self._on_done("".join(parts))
