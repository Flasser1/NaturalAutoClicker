from utils import random_delay

import sys
import time
import threading
import subprocess

if sys.platform.startswith("win"):
    import ctypes

class AutoClicker:
    def __init__(self, config):
        self.config = config
        self.running = False
        self.thread = None
        self.cps = 0

    def start(self):
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._click_loop)
            self.thread.start()

    def stop(self):
        self.running = False

    def _click_loop(self):
        click_count = 0
        start_time = time.time()
        last_update = start_time

        if sys.platform.startswith("win"):
            user32 = ctypes.windll.user32
            MOUSEEVENTF_LEFTDOWN = 0x0002
            MOUSEEVENTF_LEFTUP = 0x0004
            MOUSEEVENTF_RIGHTDOWN = 0x0008
            MOUSEEVENTF_RIGHTUP = 0x0010

            while self.running:
                if self.config.button == "left":
                    user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
                    user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
                elif self.config.button == "right":
                    user32.mouse_event(MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
                    user32.mouse_event(MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
                click_count += 1
                now = time.time()
                if now - last_update >= 1:
                    self.cps = click_count
                    click_count = 0
                    last_update = now
                if self.config.spread:
                    min_delay = max(0, self.config.delay - self.config.spread_amount)
                    sleep_time = random_delay(min_delay, self.config.delay + self.config.spread_amount)/1000.0
                else:
                    sleep_time = self.config.delay
                time.sleep(sleep_time)
        elif sys.platform.startswith("linux"):
            while self.running:
                if self.config.button == "left":
                    subprocess.call(["xdotool", "click", "1"])
                elif self.config.button == "right":
                    subprocess.call(["xdotool", "click", "3"])
                elif self.config.button == "middle":
                    subprocess.call(["xdotool", "click", "2"])
                click_count += 1
                now = time.time()
                if now - last_update >= 1.0:
                    self.cps = click_count
                    click_count = 0
                    last_update = now
                if self.config.spread:
                    min_delay = max(0, self.config.delay - self.config.spread_amount)
                    sleep_time = random_delay(min_delay, self.config.delay + self.config.spread_amount)/1000.0
                else:
                    sleep_time = self.config.delay
                time.sleep(sleep_time)