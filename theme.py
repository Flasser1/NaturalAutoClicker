"""Light and dark colours for the whole app."""
import sys
from tkinter import font, ttk

DARK = {
    "bg": "#1b1d22", "card": "#25282f", "field": "#30343d", "hover": "#3a3f4a",
    "border": "#3a3f4a", "text": "#eceef2", "muted": "#9aa1ad",
    "accent": "#5b8cff", "accent_hover": "#7aa2ff", "on_accent": "#0d1320",
    "danger": "#ff7b7b",
}
LIGHT = {
    "bg": "#f3f4f7", "card": "#ffffff", "field": "#eceef2", "hover": "#dfe3ea",
    "border": "#d3d7df", "text": "#1c1f26", "muted": "#626a78",
    "accent": "#2f62e0", "accent_hover": "#2450bd", "on_accent": "#ffffff",
    "danger": "#c62f2f",
}


def setup_fonts():
    for name in ("TkDefaultFont", "TkTextFont"):
        font.nametofont(name).configure(size=10)
    heading = font.nametofont("TkDefaultFont").copy()
    heading.configure(size=11, weight="bold")
    return heading


def apply_theme(root, dark, heading):
    """Restyle every ttk widget. Plain tk windows are handled by `style_window`."""
    c = DARK if dark else LIGHT
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(
        ".", background=c["bg"], foreground=c["text"], fieldbackground=c["field"],
        bordercolor=c["border"], lightcolor=c["card"], darkcolor=c["card"],
        troughcolor=c["field"], focuscolor=c["accent"], font="TkDefaultFont",
    )
    style.configure("Card.TFrame", background=c["card"])
    style.configure("Card.TLabel", background=c["card"])
    style.configure("Heading.TLabel", background=c["card"], font=heading)
    style.configure("Muted.TLabel", background=c["card"], foreground=c["muted"])
    style.configure("Status.TLabel", foreground=c["muted"])
    style.configure("Active.Status.TLabel", foreground=c["accent"])
    style.configure("Error.Status.TLabel", foreground=c["danger"])

    _button(style, "TButton", c["field"], c["hover"], c["text"], c)
    _button(style, "Accent.TButton", c["accent"], c["accent_hover"], c["on_accent"], c)

    style.configure(
        "Choice.Toolbutton", background=c["field"], foreground=c["text"],
        bordercolor=c["border"], relief="flat", anchor="center", padding=6,
    )
    style.map(
        "Choice.Toolbutton",
        background=[("selected", c["accent"]), ("active", c["hover"])],
        foreground=[("selected", c["on_accent"])],
    )

    style.configure(
        "TCheckbutton", background=c["card"], foreground=c["text"],
        indicatorbackground=c["field"], indicatorforeground=c["on_accent"],
        upperbordercolor=c["muted"], lowerbordercolor=c["muted"],
    )
    style.map(
        "TCheckbutton",
        background=[("active", c["card"])],
        indicatorbackground=[("selected", c["accent"]), ("active", c["hover"])],
    )

    for name in ("TEntry", "TCombobox"):
        style.configure(
            name, foreground=c["text"], insertcolor=c["text"], arrowcolor=c["text"],
            background=c["field"], padding=4, selectbackground=c["accent"],
            selectforeground=c["on_accent"],
        )
        style.map(
            name,
            fieldbackground=[("disabled", c["card"]), ("readonly", c["field"])],
            foreground=[("disabled", c["muted"])],
            bordercolor=[("focus", c["accent"])],
            background=[("active", c["hover"])],
            selectbackground=[("readonly", c["field"])],
            selectforeground=[("readonly", c["text"])],
        )

    # The drop-down list of a combobox is a plain tk widget.
    root.option_add("*TCombobox*Listbox.background", c["field"])
    root.option_add("*TCombobox*Listbox.foreground", c["text"])
    root.option_add("*TCombobox*Listbox.selectBackground", c["accent"])
    root.option_add("*TCombobox*Listbox.selectForeground", c["on_accent"])
    _restyle_open_lists(root, c)


def style_window(window, dark):
    """Colour a window's background and, on Windows, its title bar."""
    window.configure(background=(DARK if dark else LIGHT)["bg"])
    if sys.platform == "win32":
        import ctypes

        window.update_idletasks()
        handle = ctypes.windll.user32.GetParent(window.winfo_id())
        value = ctypes.c_int(int(dark))
        # 20 is DWMWA_USE_IMMERSIVE_DARK_MODE. Older Windows versions ignore it.
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            handle, 20, ctypes.byref(value), ctypes.sizeof(value)
        )


def _button(style, name, normal, hover, text, c):
    style.configure(
        name, background=normal, foreground=text, bordercolor=c["border"],
        lightcolor=normal, darkcolor=normal, relief="flat", padding=(12, 6),
    )
    style.map(
        name,
        background=[("disabled", c["card"]), ("active", hover)],
        foreground=[("disabled", c["muted"])],
        lightcolor=[("disabled", c["card"]), ("active", hover)],
        darkcolor=[("disabled", c["card"]), ("active", hover)],
    )


def _restyle_open_lists(widget, c):
    """Lists that were already opened once keep old colours unless updated."""
    for child in widget.winfo_children():
        if isinstance(child, ttk.Combobox):
            popdown = child.tk.call("ttk::combobox::PopdownWindow", child)
            child.tk.call(
                f"{popdown}.f.l", "configure", "-background", c["field"],
                "-foreground", c["text"], "-selectbackground", c["accent"],
                "-selectforeground", c["on_accent"],
            )
        _restyle_open_lists(child, c)
