"""Clicks a mouse button over and over."""
import random
import time
from collections import deque

from pynput import mouse

from worker import Worker, wait_until

MAX_LAG = 0.05  # seconds the loop may catch up after a slow click


class AutoClicker(Worker):
    def __init__(self, config):
        super().__init__()
        self.config = config
        self._mouse = mouse.Controller()
        self._recent = deque()

    @property
    def cps(self):
        """Clicks made during the last second."""
        cutoff = time.perf_counter() - 1
        return sum(1 for moment in tuple(self._recent) if moment > cutoff)

    def next_delay(self):
        """Seconds until the next click."""
        delay = self.config.delay_ms
        if self.config.spread:
            spread = self.config.spread_ms
            delay = random.uniform(max(1, delay - spread), delay + spread)
        return delay / 1000

    def _run(self, stop):
        button = mouse.Button[self.config.button]
        self._recent.clear()
        due = time.perf_counter()

        while not stop.is_set():
            self._mouse.click(button)

            now = time.perf_counter()
            self._recent.append(now)
            while self._recent[0] < now - 1:
                self._recent.popleft()

            due = max(due + self.next_delay(), now - MAX_LAG)
            wait_until(due, stop)
