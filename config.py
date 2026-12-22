"""User settings, saved between runs."""
import json
import os
import sys
from dataclasses import asdict, dataclass, fields
from pathlib import Path

BUTTONS = ("left", "right", "middle")
SPEEDS = (0.25, 0.5, 1.0, 2.0, 4.0)
MAX_DELAY_MS = 3_600_000
HOTKEY_FIELDS = ("click_hotkey", "record_hotkey", "play_hotkey")


def settings_path():
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home()))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "NaturalAutoClicker" / "settings.json"


@dataclass
class Config:
    button: str = "left"
    delay_ms: int = 100
    spread: bool = False
    spread_ms: int = 50

    click_hotkey: str = "f6"
    record_hotkey: str = "f7"
    play_hotkey: str = "f8"

    dark_mode: bool = True
    record_keyboard: bool = True

    play_speed: float = 1.0
    play_repeats: int = 1  # 0 means repeat until stopped

    @property
    def hotkeys(self):
        return [getattr(self, name) for name in HOTKEY_FIELDS]

    @classmethod
    def load(cls, path=None):
        """Read saved settings, falling back to the default for anything invalid."""
        config = cls()
        try:
            data = json.loads(Path(path or settings_path()).read_text("utf-8"))
        except (OSError, ValueError):
            return config
        if not isinstance(data, dict):
            return config

        for field in fields(cls):
            value = data.get(field.name)
            if type(value) is type(field.default):
                setattr(config, field.name, value)
        config._repair()
        return config

    def save(self, path=None):
        path = Path(path or settings_path())
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), indent=2), "utf-8")

    def _repair(self):
        if self.button not in BUTTONS:
            self.button = Config.button
        if self.play_speed not in SPEEDS:
            self.play_speed = Config.play_speed
        self.delay_ms = min(max(self.delay_ms, 1), MAX_DELAY_MS)
        self.spread_ms = min(max(self.spread_ms, 0), MAX_DELAY_MS)
        self.play_repeats = max(self.play_repeats, 0)

        if not all(self.hotkeys) or len(set(self.hotkeys)) != len(HOTKEY_FIELDS):
            for name in HOTKEY_FIELDS:
                setattr(self, name, getattr(Config, name))
