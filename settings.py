"""The settings window: hotkeys, dark mode and recording options."""
import tkinter as tk
from tkinter import ttk

from keys import key_label
from theme import style_window

HOTKEYS = {
    "click_hotkey": "Start / stop clicking",
    "record_hotkey": "Start / stop recording",
    "play_hotkey": "Start / stop playback",
}


class SettingsWindow:
    def __init__(self, app):
        self.app = app
        self.config = app.config
        self.waiting_for = None  # the hotkey that is being changed
        self.buttons = {}

        self.window = tk.Toplevel(app.root)
        self.window.title("Settings")
        self.window.resizable(False, False)
        self.window.transient(app.root)
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.window.geometry(f"+{app.root.winfo_rootx() + app.px(30)}+{app.root.winfo_rooty() + app.px(30)}")

        self._build()
        self._show_hotkeys()
        style_window(self.window, self.config.dark_mode)

    def _build(self):
        app = self.app
        ttk.Frame(self.window, height=app.px(14)).pack()

        card = app.card(self.window, "Hotkeys")
        for name, label in HOTKEYS.items():
            row = app.row(card)
            ttk.Label(row, text=label, style="Card.TLabel", width=24).pack(side="left")
            button = ttk.Button(row, width=16, command=lambda name=name: self._wait_for(name))
            button.pack(side="right")
            self.buttons[name] = button
        self.hint = ttk.Label(app.row(card), style="Muted.TLabel")
        self.hint.pack(side="left")

        card = app.card(self.window, "Appearance")
        self.dark_var = tk.BooleanVar(value=self.config.dark_mode)
        ttk.Checkbutton(
            app.row(card), text="Dark mode", variable=self.dark_var, command=self._change_theme,
        ).pack(side="left")

        card = app.card(self.window, "Recording")
        self.keyboard_var = tk.BooleanVar(value=self.config.record_keyboard)
        ttk.Checkbutton(
            app.row(card), text="Record keyboard as well as mouse",
            variable=self.keyboard_var, command=self._change_recording,
        ).pack(side="left")

    def close(self):
        self.app.settings_closed()
        self.window.destroy()

    def handle_key(self, name):
        """Use a key press as the new hotkey. Returns False if we aren't waiting for one."""
        if self.waiting_for is None:
            return False
        target, self.waiting_for = self.waiting_for, None

        hint = None
        if name != "esc":
            for other, label in HOTKEYS.items():
                if other != target and getattr(self.config, other) == name:
                    hint = f"{key_label(name)} is already used for: {label}"
                    break
            else:
                setattr(self.config, target, name)
                self.app.save_config()
                self.app.show_hotkeys()
        self._show_hotkeys(hint)
        return True

    def _wait_for(self, name):
        self.waiting_for = name
        self._show_hotkeys("Press the new key, or Esc to cancel")
        self.buttons[name].config(text="Press a key...")
        self.window.focus_set()  # so Space or Enter doesn't press the button again

    def _show_hotkeys(self, hint=None):
        for name, button in self.buttons.items():
            button.config(text=key_label(getattr(self.config, name)))
        self.hint.config(text=hint or "Click a key to change it")

    def _change_theme(self):
        self.config.dark_mode = self.dark_var.get()
        self.app.apply_theme()
        style_window(self.window, self.config.dark_mode)
        self.app.save_config()

    def _change_recording(self):
        self.config.record_keyboard = self.keyboard_var.get()
        self.app.save_config()
