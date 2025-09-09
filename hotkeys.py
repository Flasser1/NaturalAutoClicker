import keyboard

class HotkeyManager:
    def __init__(self, gui):
        self.gui = gui
        self.current_hotkey = self.gui.config.hotkey
        keyboard.add_hotkey(self.current_hotkey, self.toggle)

    def rebind_hotkey(self, new_hotkey):
        keyboard.remove_hotkey(self.current_hotkey)
        self.current_hotkey = new_hotkey
        keyboard.add_hotkey(self.current_hotkey, self.toggle)

    def toggle(self):
        if self.gui.clicker.running:
            self.gui.stop_clicker()
        else:
            self.gui.start_clicker()