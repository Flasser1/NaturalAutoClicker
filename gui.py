import tkinter as tk
from tkinter import ttk
from clicker import AutoClicker
from hotkeys import HotkeyManager
from config import Config

class AutoClickerGUI:
    def __init__(self):
        self.config = Config()
        self.clicker = AutoClicker(self.config)
        self.hotkeys = HotkeyManager(self)

        self.root = tk.Tk()
        self.root.title("Auto Clicker")
        self.root.resizable(True, True)

        icon = tk.PhotoImage(file="images/icon.png")
        self.root.iconphoto(False, icon)

        # Hotkey group
        self.hotkey_group = tk.LabelFrame(self.root, text="Hotkey", padx=10, pady=10)
        self.hotkey_group.pack(fill="x", padx=10, pady=5)
        self.hotkey_var = tk.StringVar(value=self.config.hotkey)
        self.hotkey_entry = tk.Entry(self.hotkey_group, textvariable=self.hotkey_var, width=10, state="readonly")
        tk.Label(self.hotkey_group, text="Keybind:").pack(side=tk.LEFT)
        self.hotkey_entry.pack(side=tk.LEFT, padx=5)
        self.hotkey_entry.bind("<Button-1>", self.wait_for_hotkey)

        # Mouse button group
        self.button_group = tk.LabelFrame(self.root, text="Mouse Button", padx=10, pady=10)
        self.button_group.pack(fill="x", padx=10, pady=5)
        tk.Label(self.button_group, text="Button:").pack(side=tk.LEFT)
        self.button_var = tk.StringVar(value="left")
        self.button_menu = ttk.Combobox(self.button_group, textvariable=self.button_var, values=["left", "right"], state="readonly", width=8)
        self.button_menu.pack(side=tk.LEFT, padx=5)

        # Delay group
        self.delay_group = tk.LabelFrame(self.root, text="Delay", padx=10, pady=10)
        self.delay_group.pack(fill="x", padx=10, pady=5)
        tk.Label(self.delay_group, text="Delay (ms):").pack(side=tk.LEFT)
        self.delay_var = tk.StringVar(value="100")
        vcmd = (self.root.register(self.validate_delay), "%P")
        self.delay_entry = tk.Entry(self.delay_group, textvariable=self.delay_var, width=10, validate="key", validatecommand=vcmd)
        self.delay_entry.pack(side=tk.LEFT, padx=5)
        self.cps_label = tk.Label(self.delay_group, text="CPS: Start")
        self.cps_label.pack(side=tk.LEFT, padx=10)

        #Detection group
        self.detection_group = tk.LabelFrame(self.root, text="Detection", padx=10, pady=10)
        self.detection_group.pack(fill="x", padx=10, pady=5)
        self.spread_var = tk.BooleanVar(value=False)
        self.spread_check = tk.Checkbutton(self.detection_group, text="Spread", variable=self.spread_var)
        self.spread_check.pack(side=tk.LEFT, padx=5)
        tk.Label(self.detection_group, text="Amount (ms):").pack(side=tk.LEFT)
        self.spread_amount_var = tk.StringVar(value="50")
        vcmd_spread = (self.root.register(self.validate_delay), "%P")
        self.spread_amount_entry = tk.Entry(self.detection_group, textvariable=self.spread_amount_var, width=6, validate="key", validatecommand=vcmd_spread)
        self.spread_amount_entry.pack(side=tk.LEFT, padx=5)

        # Control buttons (replace status label)
        self.button_frame = tk.Frame(self.root)
        self.button_frame.pack(pady=10)
        self.start_button = tk.Button(self.button_frame, text="Start", command=self.start_clicker, state="normal")
        self.start_button.pack(side=tk.LEFT, padx=5)
        self.stop_button = tk.Button(self.button_frame, text="Stop", command=self.stop_clicker, state="disabled")
        self.stop_button.pack(side=tk.LEFT, padx=5)

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.update_cps()
        self.root.mainloop()

    def wait_for_hotkey(self, event):
        self.hotkey_entry.config(state="normal")
        self.hotkey_entry.unbind("<Key>")
        self.hotkey_entry.bind("<Key>", self.set_hotkey)

    def set_hotkey(self, event):
        key = event.keysym.lower()
        self.hotkey_var.set(key)
        self.config.hotkey = key
        self.hotkeys.rebind_hotkey(key)
        self.hotkey_entry.unbind("<Key>")
        self.hotkey_entry.config(state="readonly")

    def start_clicker(self):
        delay = int(self.delay_var.get())
        self.config.delay = delay / 1000.0
        self.config.button = self.button_var.get()
        self.config.spread = self.spread_var.get()
        try:
            self.config.spread_amount = int(self.spread_amount_var.get())
        except ValueError:
            self.config.spread_amount = 0
        self.clicker.start()
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")

    def stop_clicker(self):
        self.clicker.stop()
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")

    def on_close(self):
        self.clicker.stop()
        self.root.destroy()

    def update_cps(self):
        if self.clicker.running:
            cps = self.clicker.cps
            self.cps_label.config(text=f"CPS: {cps}")
        else:
            self.cps_label.config(text="CPS: Start")
        self.root.after(200, self.update_cps)

    def validate_delay(self, value):
        return value.isdigit() or value == ""
    
    def run(self):
        self.root.mainloop()