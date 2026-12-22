"""Records mouse and keyboard input, and plays it back."""
import json
import time
from dataclasses import dataclass
from pathlib import Path

from pynput import keyboard, mouse

from keys import key_from_json, key_name, key_to_json
from worker import Worker, wait_until

MOVE_INTERVAL = 0.008  # keep at most ~125 mouse positions per second
FILE_VERSION = 1


@dataclass
class Event:
    time: float  # seconds since the recording started
    kind: str  # "move", "button", "scroll" or "key"
    x: int = 0
    y: int = 0
    dx: int = 0
    dy: int = 0
    button: str = ""
    key: object = None
    pressed: bool = False


class Recorder:
    def __init__(self, config):
        self.config = config
        self.running = False
        self.events = []
        self._listeners = []
        self._started = 0.0
        self._last_move = 0.0

    def start(self):
        if self.running:
            return
        self.events = []
        self._last_move = -1.0
        self._started = time.perf_counter()
        self._listeners = [
            mouse.Listener(on_move=self._move, on_click=self._click, on_scroll=self._scroll)
        ]
        if self.config.record_keyboard:
            self._listeners.append(
                keyboard.Listener(
                    on_press=lambda key: self._key(key, True),
                    on_release=lambda key: self._key(key, False),
                )
            )
        self.running = True
        for listener in self._listeners:
            listener.start()

    def stop(self, drop_last_click=False):
        """Finish recording. `drop_last_click` removes the click on the stop button."""
        if not self.running:
            return
        self.running = False
        for listener in self._listeners:
            listener.stop()
        if drop_last_click:
            for index in range(len(self.events) - 1, -1, -1):
                if self.events[index].kind == "button" and self.events[index].pressed:
                    del self.events[index:]
                    break

    def _add(self, kind, **values):
        if self.running:
            self.events.append(Event(time.perf_counter() - self._started, kind, **values))

    def _move(self, x, y):
        now = time.perf_counter() - self._started
        if now - self._last_move >= MOVE_INTERVAL:
            self._last_move = now
            self._add("move", x=x, y=y)

    def _click(self, x, y, button, pressed):
        self._add("button", x=x, y=y, button=button.name, pressed=pressed)

    def _scroll(self, x, y, dx, dy):
        self._add("scroll", x=x, y=y, dx=dx, dy=dy)

    def _key(self, key, pressed):
        if key is None or key_name(key) in self.config.hotkeys:
            return
        self._add("key", key=key, pressed=pressed)


class Player(Worker):
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.events = []
        self.round = 0
        self._mouse = mouse.Controller()
        self._keyboard = keyboard.Controller()

    def _run(self, stop):
        events = list(self.events)
        speed, repeats = self.config.play_speed, self.config.play_repeats
        self.round = 0
        while events and not stop.is_set() and (repeats == 0 or self.round < repeats):
            self.round += 1
            self._play_once(events, speed, stop)

    def _play_once(self, events, speed, stop):
        held = {}  # whatever is still down when we finish or get stopped
        started = time.perf_counter()
        try:
            for event in events:
                if wait_until(started + event.time / speed, stop):
                    return
                self._perform(event, held)
        finally:
            for device, item in held.values():
                device.release(item)

    def _perform(self, event, held):
        if event.kind == "key":
            name = key_name(event.key)
            if name in self.config.hotkeys:
                return  # would stop the playback
            self._press_or_release(self._keyboard, event.key, name, event.pressed, held)
            return

        self._mouse.position = (event.x, event.y)
        if event.kind == "button":
            button = mouse.Button[event.button]
            self._press_or_release(self._mouse, button, button, event.pressed, held)
        elif event.kind == "scroll":
            self._mouse.scroll(event.dx, event.dy)

    @staticmethod
    def _press_or_release(device, item, name, pressed, held):
        if pressed:
            device.press(item)
            held[name] = (device, item)
        elif name in held:
            # Release what was pressed: "A" may come up as "a" if Shift went up first.
            held.pop(name)[0].release(item)


def save_recording(events, path):
    rows = []
    for event in events:
        row = {"time": round(event.time, 4), "kind": event.kind}
        if event.kind == "key":
            row.update(key=key_to_json(event.key), pressed=event.pressed)
        else:
            row.update(x=event.x, y=event.y)
            if event.kind == "button":
                row.update(button=event.button, pressed=event.pressed)
            elif event.kind == "scroll":
                row.update(dx=event.dx, dy=event.dy)
        rows.append(row)
    Path(path).write_text(json.dumps({"version": FILE_VERSION, "events": rows}), "utf-8")


def load_recording(path):
    """Read a saved recording. Raises ValueError if it isn't one."""
    try:
        data = json.loads(Path(path).read_text("utf-8"))
        if data["version"] != FILE_VERSION:
            raise ValueError("unknown version")
        events = []
        for row in data["events"]:
            event = Event(float(row["time"]), row["kind"])
            if event.kind == "key":
                event.key, event.pressed = key_from_json(row["key"]), bool(row["pressed"])
            elif event.kind in ("move", "button", "scroll"):
                event.x, event.y = int(row["x"]), int(row["y"])
                if event.kind == "button":
                    event.button, event.pressed = mouse.Button[row["button"]].name, bool(row["pressed"])
                elif event.kind == "scroll":
                    event.dx, event.dy = int(row["dx"]), int(row["dy"])
            else:
                raise ValueError("unknown event")
            events.append(event)
        return events
    except (KeyError, TypeError, AttributeError, ValueError) as error:
        raise ValueError("This file is not a valid recording.") from error
