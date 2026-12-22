"""The main window."""
import queue
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from clicker import AutoClicker
from config import BUTTONS, MAX_DELAY_MS, SPEEDS, Config
from hotkeys import HotkeyListener
from keys import key_label
from recorder import Player, Recorder, load_recording, save_recording
from settings import SettingsWindow
from theme import apply_theme, setup_fonts, style_window

ICON = Path(__file__).with_name("images") / "icon.png"
REFRESH_MS = 20
RECORDING_FILES = [("Recording", "*.json")]


class AutoClickerApp:
    def __init__(self):
        self.config = Config.load()
        self.clicker = AutoClicker(self.config)
        self.recorder = Recorder(self.config)
        self.player = Player(self.config)
        self.recording = []
        self.error = ""
        self.settings = None

        # Hotkeys arrive on another thread, and tkinter must only be used from this one.
        self.pressed_keys = queue.SimpleQueue()
        self.hotkeys = HotkeyListener(self.pressed_keys.put)

        self.root = tk.Tk()
        self.root.title("Auto Clicker")
        self.root.resizable(False, False)
        self.root.iconphoto(True, tk.PhotoImage(file=ICON))
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.scale = self.root.winfo_fpixels("1i") / 96
        self.heading = setup_fonts()

        self._create_variables()
        self._build()
        self.apply_theme()
        self.show_hotkeys()

    def run(self):
        self.hotkeys.start()
        self._refresh()
        self.root.mainloop()

    def close(self):
        self.stop_all()
        self.hotkeys.stop()
        self._read_inputs()
        self.save_config()
        self.root.destroy()

    # --- Layout -----------------------------------------------------------

    def px(self, size):
        """Scale a pixel size to the screen's zoom level."""
        return round(size * self.scale)

    def card(self, parent, title):
        frame = ttk.Frame(parent, style="Card.TFrame", padding=self.px(14))
        frame.pack(fill="x", padx=self.px(14), pady=(0, self.px(12)))
        ttk.Label(frame, text=title, style="Heading.TLabel").pack(anchor="w")
        return frame

    def row(self, parent, label=None):
        frame = ttk.Frame(parent, style="Card.TFrame")
        frame.pack(fill="x", pady=(self.px(10), 0))
        if label:
            ttk.Label(frame, text=label, style="Card.TLabel", width=14).pack(side="left")
        return frame

    def _create_variables(self):
        config = self.config
        self.button_var = tk.StringVar(value=config.button)
        self.delay_var = tk.StringVar(value=config.delay_ms)
        self.spread_var = tk.BooleanVar(value=config.spread)
        self.spread_ms_var = tk.StringVar(value=config.spread_ms)
        self.speed_var = tk.StringVar(value=f"{config.play_speed:g}x")
        self.repeats_var = tk.StringVar(value=config.play_repeats)

    def _build(self):
        gap = self.px(6)
        header = ttk.Frame(self.root, padding=self.px(14))
        header.pack(fill="x")
        self.status = ttk.Label(header, style="Status.TLabel", width=34)
        self.status.pack(side="left")
        ttk.Button(header, text="Settings", command=self.open_settings).pack(side="right")

        card = self.card(self.root, "Auto click")
        row = self.row(card, "Mouse button")
        for button in BUTTONS:
            ttk.Radiobutton(
                row, text=button.title(), value=button, variable=self.button_var,
                style="Choice.Toolbutton", width=8,
            ).pack(side="left", padx=(0, gap))
        row = self.row(card, "Delay")
        self._number(row, self.delay_var)
        ttk.Label(row, text="ms between clicks", style="Muted.TLabel").pack(side="left", padx=gap)
        row = self.row(card, "Random spread")
        self._number(row, self.spread_ms_var)
        ttk.Label(row, text="ms", style="Muted.TLabel").pack(side="left", padx=gap)
        ttk.Checkbutton(row, text="On", variable=self.spread_var).pack(side="left", padx=gap)
        row = self.row(card)
        # Two buttons, because a single one would be toggled by the clicker's own clicks.
        self.start_button = ttk.Button(row, style="Accent.TButton", command=self.start_clicking)
        self.start_button.pack(side="left", expand=True, fill="x", padx=(0, gap))
        self.stop_button = ttk.Button(row, command=self.stop_all)
        self.stop_button.pack(side="left", expand=True, fill="x")

        card = self.card(self.root, "Record and playback")
        row = self.row(card)
        self.record_button = ttk.Button(row, command=self.click_record)
        self.record_button.pack(side="left", expand=True, fill="x", padx=(0, gap))
        self.play_button = ttk.Button(row, command=self.toggle_playback)
        self.play_button.pack(side="left", expand=True, fill="x")
        row = self.row(card, "Speed")
        ttk.Combobox(
            row, textvariable=self.speed_var, values=[f"{speed:g}x" for speed in SPEEDS],
            state="readonly", width=6,
        ).pack(side="left")
        row = self.row(card, "Repeat")
        self._number(row, self.repeats_var)
        ttk.Label(row, text="times (0 = until stopped)", style="Muted.TLabel").pack(side="left", padx=gap)
        row = self.row(card)
        self.recording_label = ttk.Label(row, style="Muted.TLabel")
        self.recording_label.pack(side="left")
        self.save_button = ttk.Button(row, text="Save", command=self.save_recording)
        self.save_button.pack(side="right")
        self.load_button = ttk.Button(row, text="Load", command=self.load_recording)
        self.load_button.pack(side="right", padx=gap)

    def _number(self, parent, variable):
        only_digits = (self.root.register(lambda text: text == "" or (text.isdecimal() and len(text) <= 7)), "%P")
        ttk.Entry(
            parent, textvariable=variable, width=8, validate="key", validatecommand=only_digits,
        ).pack(side="left")

    # --- Settings ---------------------------------------------------------

    def open_settings(self):
        if self.settings is None:
            self.stop_all()
            self.settings = SettingsWindow(self)
        self.settings.window.lift()

    def settings_closed(self):
        self.settings = None

    def apply_theme(self):
        apply_theme(self.root, self.config.dark_mode, self.heading)
        style_window(self.root, self.config.dark_mode)

    def show_hotkeys(self):
        click, record, play = map(key_label, self.config.hotkeys)
        self.start_button.config(text=f"Start ({click})")
        self.stop_button.config(text=f"Stop ({click})")
        self.record_text = f"Record ({record})", f"Stop recording ({record})"
        self.play_text = f"Play ({play})", f"Stop ({play})"

    def save_config(self):
        try:
            self.config.save()
        except OSError as error:
            self.error = f"Could not save settings: {error.strerror}"

    def _read_inputs(self):
        """Copy the window's fields to the config, putting empty fields back to valid values."""
        config = self.config
        config.button = self.button_var.get()
        config.spread = self.spread_var.get()
        config.delay_ms = self._number_value(self.delay_var, config.delay_ms, 1)
        config.spread_ms = self._number_value(self.spread_ms_var, config.spread_ms, 0)
        config.play_repeats = self._number_value(self.repeats_var, config.play_repeats, 0)
        config.play_speed = float(self.speed_var.get().rstrip("x"))

    @staticmethod
    def _number_value(variable, fallback, minimum):
        text = variable.get()
        value = min(max(int(text), minimum), MAX_DELAY_MS) if text else fallback
        variable.set(value)
        return value

    # --- Actions ----------------------------------------------------------

    @property
    def busy(self):
        return self.clicker.running or self.recorder.running or self.player.running

    def stop_all(self):
        self.clicker.stop()
        self.player.stop()
        self._finish_recording()

    def start_clicking(self):
        self._prepare()
        self.clicker.start()

    def start_recording(self):
        self._prepare()
        self.recorder.start()

    def click_record(self):
        if self.recorder.running:
            self._finish_recording(drop_last_click=True)
        else:
            self.start_recording()

    def _finish_recording(self, drop_last_click=False):
        if self.recorder.running:
            self.recorder.stop(drop_last_click)
            self.recording = self.recorder.events

    def toggle_playback(self):
        if self.player.running:
            self.player.stop()
            return
        self._prepare()
        if self.recording:
            self.player.events = self.recording
            self.player.start()
        else:
            self.error = "Nothing recorded yet"

    def _prepare(self):
        self.stop_all()
        self.error = ""
        self.clicker.error = self.player.error = None
        self._read_inputs()

    def _handle_key(self, name):
        if self.settings is not None and self.settings.handle_key(name):
            return
        if name not in self.config.hotkeys:
            return
        if self.busy:  # any hotkey stops whatever is running
            self.stop_all()
        elif name == self.config.click_hotkey:
            self.start_clicking()
        elif name == self.config.record_hotkey:
            self.start_recording()
        else:
            self.toggle_playback()

    def save_recording(self):
        path = filedialog.asksaveasfilename(
            parent=self.root, defaultextension=".json", filetypes=RECORDING_FILES
        )
        if path:
            try:
                save_recording(self.recording, path)
            except OSError as error:
                messagebox.showerror("Save recording", str(error), parent=self.root)

    def load_recording(self):
        path = filedialog.askopenfilename(parent=self.root, filetypes=RECORDING_FILES)
        if path:
            try:
                self.recording = load_recording(path)
            except (OSError, ValueError) as error:
                messagebox.showerror("Load recording", str(error), parent=self.root)

    # --- Keeping the window up to date --------------------------------------

    def _refresh(self):
        while not self.pressed_keys.empty():
            self._handle_key(self.pressed_keys.get())
        self._show_state()
        self.root.after(REFRESH_MS, self._refresh)

    def _show_state(self):
        clicking, recording, playing = (
            self.clicker.running, self.recorder.running, self.player.running,
        )
        error = self.error or self.clicker.error or self.player.error
        if clicking:
            text, style = f"Clicking, {self.clicker.cps} clicks per second", "Active.Status.TLabel"
        elif recording:
            text, style = f"Recording, {len(self.recorder.events)} events", "Active.Status.TLabel"
        elif playing:
            total = self.config.play_repeats or "∞"
            text, style = f"Playing, round {self.player.round} of {total}", "Active.Status.TLabel"
        elif error:
            text, style = str(error), "Error.Status.TLabel"
        else:
            text, style = "Ready", "Status.TLabel"
        self.status.config(text=text, style=style)

        self._enable(self.start_button, not (clicking or recording or playing))
        self._enable(self.stop_button, clicking)
        self._enable(self.record_button, not (clicking or playing))
        self._enable(self.play_button, playing or bool(self.recording) and not (clicking or recording))
        self._enable(self.save_button, bool(self.recording) and not recording)
        self._enable(self.load_button, not (recording or playing))
        self.record_button.config(text=self.record_text[recording])
        self.play_button.config(text=self.play_text[playing])
        if self.recording:
            summary = f"{len(self.recording)} events, {self.recording[-1].time:.1f} s"
        else:
            summary = "No recording yet"
        self.recording_label.config(text=summary)

    @staticmethod
    def _enable(button, enabled):
        button.state(["!disabled" if enabled else "disabled"])
