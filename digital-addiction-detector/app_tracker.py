"""
Foreground app tracker for Windows.
Uses win32 APIs to detect which app is in focus every second,
accumulates per-app usage, fires alerts when limits are hit.
"""

import time
import threading
import ctypes
import ctypes.wintypes
from datetime import date, datetime
from collections import defaultdict
import json
import os

# Win32 imports
try:
    import win32gui
    import win32process
    import win32api
    import psutil
    WIN32_OK = True
except ImportError:
    WIN32_OK = False

_BASE = os.path.dirname(__file__)


def get_active_app() -> tuple[str, str]:
    """Return (app_name, window_title) of the currently focused window."""
    if not WIN32_OK:
        return ("Unknown", "")
    try:
        hwnd = win32gui.GetForegroundWindow()
        if not hwnd:
            return ("Unknown", "")
        title = win32gui.GetWindowText(hwnd)
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        proc = psutil.Process(pid)
        name = proc.name().replace(".exe", "")
        return (name, title)
    except Exception:
        return ("Unknown", "")


class AppUsageTracker:
    """
    Tracks per-app screen time in the background.
    Fires alert_callback(app_name, seconds, level) when thresholds are hit.
    """

    def __init__(self, username: str, alert_callback=None):
        self.username       = username
        self.alert_callback = alert_callback
        self._running       = False
        self._thread        = None
        self._lock          = threading.Lock()

        # { app_name: seconds_today }
        self.usage: dict[str, int] = self._load_today()

        # Per-app limits { app_name: seconds }  — set by user
        self.app_limits: dict[str, int] = {}

        # Global daily limit
        self.global_warning = 2 * 3600
        self.global_danger  = 4 * 3600

        # Track which alerts already fired today
        self._alerted: dict[str, int] = {}   # app -> last level alerted
        self._global_alerted = 0

        self._today = date.today()

    # ── Public ────────────────────────────────────────────────────

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread  = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        self._save()

    def set_global_thresholds(self, warning_h: float, danger_h: float):
        self.global_warning = warning_h * 3600
        self.global_danger  = danger_h  * 3600

    def set_app_limit(self, app_name: str, hours: float):
        self.app_limits[app_name.lower()] = int(hours * 3600)

    def get_usage(self) -> dict[str, int]:
        with self._lock:
            return dict(self.usage)

    def get_total_today(self) -> int:
        with self._lock:
            return sum(self.usage.values())

    def get_top_apps(self, n=5) -> list[tuple[str, int]]:
        with self._lock:
            return sorted(self.usage.items(), key=lambda x: x[1], reverse=True)[:n]

    def get_status(self) -> str:
        total = self.get_total_today()
        if total >= self.global_danger:   return "danger"
        if total >= self.global_warning:  return "warning"
        return "safe"

    # ── Internal ──────────────────────────────────────────────────

    def _loop(self):
        while self._running:
            # Midnight reset
            if date.today() != self._today:
                self._save()
                with self._lock:
                    self.usage = {}
                    self._alerted = {}
                    self._global_alerted = 0
                self._today = date.today()

            app_name, _ = get_active_app()
            if app_name and app_name.lower() not in ("", "unknown"):
                with self._lock:
                    key = app_name.lower()
                    self.usage[key] = self.usage.get(key, 0) + 1

            self._check_alerts(app_name)
            time.sleep(1)

    def _check_alerts(self, current_app: str):
        total = self.get_total_today()

        # Global alert
        g_level = 2 if total >= self.global_danger else (1 if total >= self.global_warning else 0)
        if g_level > self._global_alerted and self.alert_callback:
            self._global_alerted = g_level
            self.alert_callback("__global__", total, g_level)

        # Per-app alert
        if current_app:
            key = current_app.lower()
            limit = self.app_limits.get(key)
            if limit:
                app_secs = self.usage.get(key, 0)
                a_level = 2 if app_secs >= limit else (1 if app_secs >= limit * 0.75 else 0)
                prev = self._alerted.get(key, 0)
                if a_level > prev and self.alert_callback:
                    self._alerted[key] = a_level
                    self.alert_callback(current_app, app_secs, a_level)

    def _data_path(self) -> str:
        return os.path.join(_BASE, f"appusage_{self.username}_{date.today()}.json")

    def _load_today(self) -> dict:
        p = self._data_path()
        if os.path.exists(p):
            try:
                with open(p) as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _save(self):
        try:
            with open(self._data_path(), "w") as f:
                json.dump(self.usage, f, indent=2)
        except Exception as e:
            print(f"[AppTracker] save error: {e}")
