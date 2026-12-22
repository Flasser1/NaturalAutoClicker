"""Turns pynput keys into names that can be shown, compared and saved."""
from pynput import keyboard

_LABELS = {
    "cmd": "Win", "ctrl_l": "Left Ctrl", "ctrl_r": "Right Ctrl",
    "shift": "Shift", "shift_r": "Right Shift", "alt_l": "Left Alt",
    "alt_r": "Right Alt", "alt_gr": "Alt Gr", "esc": "Esc",
}


def key_name(key):
    """A stable name: 'f6', 'space', 'a', or 'vk173' for keys without a character."""
    if isinstance(key, keyboard.Key):
        return key.name
    if key.char and key.char.isprintable():
        return key.char.lower()
    return f"vk{key.vk}"


def key_label(name):
    """The name as shown to the user."""
    if name in _LABELS:
        return _LABELS[name]
    if name.startswith("vk") and name[2:].isdigit():
        return f"Key {name[2:]}"
    return name.replace("_", " ").title()


def key_to_json(key):
    if isinstance(key, keyboard.Key):
        return {"name": key.name}
    return {"vk": key.vk, "char": key.char}


def key_from_json(data):
    if "name" in data:
        return keyboard.Key[data["name"]]
    vk, char = data.get("vk"), data.get("char")
    if isinstance(vk, int):
        return keyboard.KeyCode(vk=vk, char=char)
    if isinstance(char, str) and len(char) == 1:
        return keyboard.KeyCode.from_char(char)
    raise ValueError("unknown key")
