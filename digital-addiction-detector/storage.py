# storage.py
# Handles saving and loading screen time data for each user.
# Each user gets their own JSON file so multiple people can use the app.

import json
import os
from datetime import date, timedelta

# Base directory — same folder as this file
BASE_DIR = os.path.dirname(__file__)


def _get_path(username: str) -> str:
    # Each user's data is stored in a separate file like: data_john.json
    return os.path.join(BASE_DIR, f"data_{username}.json")


def _load(username: str) -> dict:
    path = _get_path(username)
    if not os.path.exists(path):
        return {"daily_log": {}, "streak": 0}
    try:
        with open(path, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        # If file is corrupted, start fresh
        return {"daily_log": {}, "streak": 0}


def _save(username: str, data: dict):
    try:
        with open(_get_path(username), "w") as f:
            json.dump(data, f, indent=2)
    except IOError as e:
        print(f"[Storage] Could not save data: {e}")


def log_day(username: str, seconds: int, limit_seconds: int):
    """
    Save today's screen time for a user.
    Also recalculates the streak (consecutive days under the limit).
    """
    data  = _load(username)
    today = str(date.today())

    # Save today's total
    data["daily_log"][today] = seconds

    # Count streak: how many days in a row were under the limit?
    streak = 0
    for day_str in sorted(data["daily_log"].keys(), reverse=True):
        if data["daily_log"][day_str] <= limit_seconds:
            streak += 1
        else:
            break  # streak broken

    data["streak"] = streak
    _save(username, data)
    return streak


def get_weekly_log(username: str) -> list:
    """
    Returns the last 7 days as a list of (day_label, seconds) tuples.
    Example: [("Mon", 3600), ("Tue", 7200), ...]
    """
    data  = _load(username)
    log   = data.get("daily_log", {})
    today = date.today()

    result = []
    for i in range(6, -1, -1):
        day     = today - timedelta(days=i)
        label   = day.strftime("%a")          # Mon, Tue, etc.
        seconds = log.get(str(day), 0)
        result.append((label, seconds))

    return result


def get_streak(username: str) -> int:
    """Returns the current streak (days under limit in a row)."""
    return _load(username).get("streak", 0)


def get_today(username: str) -> int:
    """Returns seconds already logged for today (from previous sessions)."""
    return _load(username).get("daily_log", {}).get(str(date.today()), 0)
