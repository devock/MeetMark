from typing import Callable, Optional

from src.i18n import tr


class HotkeyManager:
    """Raccourci clavier global.

    Deux modes :
    - "toggle" (défaut) : chaque appui appelle `callback` (démarre/arrête).
    - "push_to_talk" : `on_press` à l'enfoncement complet de la combinaison,
      `on_release` dès qu'une touche de la combinaison est relâchée.
    """

    def __init__(
        self,
        hotkey_str: str,
        callback: Callable | None = None,
        mode: str = "toggle",
        on_press: Optional[Callable] = None,
        on_release: Optional[Callable] = None,
    ):
        self._hotkey_str = hotkey_str
        self._callback = callback
        self._mode = mode
        self._on_press = on_press
        self._on_release = on_release
        self._listener = None

    def start(self) -> None:
        try:
            from pynput import keyboard as kb

            if self._mode == "push_to_talk":
                self._listener = self._build_ptt_listener(kb)
            else:
                self._listener = kb.GlobalHotKeys({self._hotkey_str: self._callback})
            self._listener.daemon = True
            self._listener.start()
        except Exception as exc:
            raise RuntimeError(tr("hotkey_failed", hotkey=self._hotkey_str, error=exc)) from exc

    def _build_ptt_listener(self, kb):
        combo = set(kb.HotKey.parse(self._hotkey_str))
        pressed: set = set()
        state = {"active": False}
        listener = None

        def canonical(key):
            return listener.canonical(key)

        def on_press(key):
            pressed.add(canonical(key))
            if not state["active"] and combo <= pressed:
                state["active"] = True
                if self._on_press:
                    self._on_press()

        def on_release(key):
            k = canonical(key)
            pressed.discard(k)
            if state["active"] and k in combo:
                state["active"] = False
                if self._on_release:
                    self._on_release()

        listener = kb.Listener(on_press=on_press, on_release=on_release)
        return listener

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()
            self._listener = None

    def update_hotkey(self, new_hotkey_str: str) -> None:
        self.stop()
        self._hotkey_str = new_hotkey_str
        self.start()
