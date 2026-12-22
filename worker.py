"""Background thread that can be stopped instantly, with accurate timing."""
import sys
import threading
import time


class Worker:
    """Runs `_run(stop)` in a thread. Subclasses return once `stop` is set."""

    def __init__(self):
        self.error = None
        self._stop = threading.Event()
        self._thread = None

    @property
    def running(self):
        return self._thread is not None and self._thread.is_alive()

    def start(self):
        if self.running:
            return
        self.error = None
        # A new event per run, so an old thread can never be revived.
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._main, args=(self._stop,), daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1)

    def _main(self, stop):
        _set_fine_timer(True)
        try:
            self._run(stop)
        except Exception as error:  # shown in the window instead of dying silently
            self.error = error
        finally:
            _set_fine_timer(False)

    def _run(self, stop):
        raise NotImplementedError


def wait_until(deadline, stop):
    """Sleep until `deadline` (time.perf_counter). Returns True if stopped."""
    return stop.wait(max(0.0, deadline - time.perf_counter()))


def _set_fine_timer(enabled):
    """Windows sleeps in steps of about 15 ms unless asked for 1 ms steps."""
    if sys.platform == "win32":
        import ctypes

        winmm = ctypes.windll.winmm
        (winmm.timeBeginPeriod if enabled else winmm.timeEndPeriod)(1)
