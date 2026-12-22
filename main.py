import sys


def enable_dpi_awareness():
    """Make Windows report real pixels, so recorded positions play back exactly."""
    if sys.platform != "win32":
        return
    import ctypes

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        ctypes.windll.user32.SetProcessDPIAware()


if __name__ == "__main__":
    # Has to happen before pynput or tkinter touch the screen.
    enable_dpi_awareness()

    from gui import AutoClickerApp

    AutoClickerApp().run()
