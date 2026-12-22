"""Global hotkeys that work while another window has focus."""
from pynput import keyboard

from keys import key_name


class HotkeyListener:
    """Calls `on_key(name)` once per key press, from the listener's thread."""

    def __init__(self, on_key):
        self._on_key = on_key
        self._held = set()
        self._listener = keyboard.Listener(on_press=self._press, on_release=self._release)
        self._listener.daemon = True

    def start(self):
        self._listener.start()

    def stop(self):
        self._listener.stop()

    def _press(self, key):
        if key is None:
            return
        name = key_name(key)
        if name not in self._held:  # ignore auto-repeat while a key is held
            self._held.add(name)
            self._on_key(name)

    def _release(self, key):
        if key is not None:
            self._held.discard(key_name(key))
