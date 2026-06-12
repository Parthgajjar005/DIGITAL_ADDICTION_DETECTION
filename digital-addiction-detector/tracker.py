# tracker.py
# Core screen time tracker — fixed pause/resume bug.
#
# THE BUG THAT WAS HERE:
#   stop() set is_tracking=False but get_today_total() still called
#   get_session_seconds() which kept counting because session_start
#   never changed. Fix: when stopped, freeze the total into base_today
#   and set session_start to None so get_session_seconds() returns 0.

import time
import threading
from datetime import date

import storage


class ScreenTimeTracker:

    def __init__(self, username: str, alert_callback=None):
        self.username       = username
        self.alert_callback = alert_callback

        # Load seconds already logged today from previous sessions
        self.base_today    = storage.get_today(username)

        # session_start is None when paused — this is the key fix
        self.session_start = None
        self.is_tracking   = False
        self._thread       = None
        self._lock         = threading.Lock()

        # Alert thresholds
        self.alert_hours  = [1, 2, 3]
        self.warning_hour = 2
        self.danger_hour  = 3

        # Which alert hours have already fired today (no repeat spam)
        self._alerts_fired = set()
        self._today        = date.today()

    # ── Public API ────────────────────────────────────────────────

    def start(self):
        """Start or resume tracking."""
        if self.is_tracking:
            return  # already running

        self.is_tracking   = True
        self.session_start = time.time()   # fresh session start
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        """
        Pause tracking.
        KEY FIX: freeze the current session into base_today BEFORE
        setting is_tracking=False, then set session_start=None so
        get_session_seconds() returns 0 while paused.
        """
        if not self.is_tracking:
            return

        # Freeze current session time into base so it's not lost
        with self._lock:
            self.base_today   += self.get_session_seconds()
            self.session_start = None   # paused — no active session
        self.is_tracking = False

        # Save to disk
        self._save()

    def get_session_seconds(self) -> int:
        """
        Seconds in the CURRENT active session.
        Returns 0 if paused (session_start is None).
        """
        if self.session_start is None:
            return 0
        return int(time.time() - self.session_start)

    def get_today_total(self) -> int:
        """
        Total screen time today = previously logged + current session.
        When paused, session seconds = 0, so total stays frozen.
        """
        return self.base_today + self.get_session_seconds()

    def get_status(self) -> str:
        total_hours = self.get_today_total() / 3600
        if total_hours >= self.danger_hour:  return "danger"
        if total_hours >= self.warning_hour: return "warning"
        return "safe"

    def get_progress_pct(self) -> float:
        limit = self.danger_hour * 3600
        return min(self.get_today_total() / limit * 100, 100)

    def set_limits(self, warning_hours: float, danger_hours: float):
        self.warning_hour = warning_hours
        self.danger_hour  = danger_hours
        self.alert_hours  = sorted(set([1, warning_hours, danger_hours]))

    def is_paused(self) -> bool:
        """True when tracking is stopped (on break)."""
        return not self.is_tracking

    @staticmethod
    def format_time(seconds: int) -> str:
        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60
        return f"{h:02d}:{m:02d}:{s:02d}"

    # ── Internal ──────────────────────────────────────────────────

    def _loop(self):
        """Background thread — ticks every second."""
        while self.is_tracking:
            time.sleep(1)

            # Midnight reset
            if date.today() != self._today:
                self._save()
                with self._lock:
                    self.base_today    = 0
                    self.session_start = time.time()
                    self._alerts_fired = set()
                self._today = date.today()

            self._check_alerts()

    def _check_alerts(self):
        """Fire alert callback at 1h, 2h, 3h — once each per day."""
        total_hours = self.get_today_total() / 3600
        for threshold in self.alert_hours:
            if total_hours >= threshold and threshold not in self._alerts_fired:
                self._alerts_fired.add(threshold)
                if self.alert_callback:
                    self.alert_callback(threshold, self.get_today_total())

    def _save(self):
        storage.log_day(
            self.username,
            self.get_today_total(),
            self.danger_hour * 3600
        )
