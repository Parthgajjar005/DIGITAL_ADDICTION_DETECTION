# admin.py
# Admin module — manage users, define rules, generate reports.
# Admin account is created automatically on first run.
# Admin can see all users, their stats, set limits, and export reports.

import json
import os
from datetime import date, timedelta

import bcrypt
import storage

USERS_FILE = os.path.join(os.path.dirname(__file__), "users.json")


# ── Load / Save helpers ───────────────────────────────────────────

def _load() -> dict:
    if not os.path.exists(USERS_FILE):
        return {}
    try:
        with open(USERS_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}


def _save(data: dict):
    with open(USERS_FILE, "w") as f:
        json.dump(data, f, indent=2)


# ── Admin account setup ───────────────────────────────────────────

def ensure_admin_exists():
    """
    Creates the default admin account if it doesn't exist yet.
    Default credentials: username=admin, password=admin123
    Admin should change password after first login.
    """
    users = _load()
    if "admin" not in users:
        hashed = bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode()
        users["admin"] = {
            "name":      "Administrator",
            "password":  hashed,
            "is_admin":  True,
            "onboarded": True,
            "profile":   {},
            "tasks":     [],
        }
        _save(users)
        print("[Admin] Default admin account created. Username: admin, Password: admin123")


def is_admin(username: str) -> bool:
    """Check if a username has admin privileges."""
    users = _load()
    return users.get(username.lower(), {}).get("is_admin", False)


# ── User management ───────────────────────────────────────────────

def get_all_users() -> list:
    """
    Returns a list of all non-admin users with their stats.
    Used by the admin dashboard to show all registered users.
    """
    users  = _load()
    result = []

    for username, data in users.items():
        if data.get("is_admin"):
            continue  # skip admin account itself

        profile = data.get("profile", {})
        today   = storage.get_today(username)
        streak  = storage.get_streak(username)
        weekly  = storage.get_weekly_log(username)
        avg     = sum(s for _, s in weekly) // max(sum(1 for _, s in weekly if s > 0), 1)

        danger_limit = profile.get("danger_hours", 3) * 3600
        status = "danger" if today >= danger_limit else \
                 "warning" if today >= danger_limit * 0.66 else "safe"

        result.append({
            "username":      username,
            "name":          data.get("name", username),
            "onboarded":     data.get("onboarded", False),
            "risk":          profile.get("risk", "Unknown"),
            "today_seconds": today,
            "today_h":       today // 3600,
            "today_m":       (today % 3600) // 60,
            "streak":        streak,
            "avg_seconds":   avg,
            "warning_hours": profile.get("warning_hours", 2),
            "danger_hours":  profile.get("danger_hours", 3),
            "status":        status,
        })

    # Sort by today's usage — highest first
    result.sort(key=lambda x: x["today_seconds"], reverse=True)
    return result


def set_user_limit(username: str, warning_hours: float, danger_hours: float) -> bool:
    """
    Admin sets screen time limits for a specific user.
    Overrides whatever the user set themselves.
    """
    users = _load()
    username = username.lower()
    if username not in users:
        return False

    if "profile" not in users[username]:
        users[username]["profile"] = {}

    users[username]["profile"]["warning_hours"] = warning_hours
    users[username]["profile"]["danger_hours"]  = danger_hours
    _save(users)
    return True


def delete_user(username: str) -> bool:
    """Admin deletes a user account."""
    users    = _load()
    username = username.lower()
    if username not in users or users[username].get("is_admin"):
        return False
    del users[username]
    _save(users)
    return True


def get_user_count() -> int:
    """Total number of regular (non-admin) users."""
    return sum(1 for u in _load().values() if not u.get("is_admin"))


# ── Rules / Global settings ───────────────────────────────────────

RULES_FILE = os.path.join(os.path.dirname(__file__), "admin_rules.json")

DEFAULT_RULES = {
    "global_warning_hours": 2.0,
    "global_danger_hours":  3.0,
    "alert_message_1h":     "You've been on screen for 1 hour. Take a short break!",
    "alert_message_2h":     "2 hours of screen time. Your eyes need rest.",
    "alert_message_3h":     "3+ hours! Seriously — put the phone down.",
    "max_daily_hours":      6.0,
}


def get_rules() -> dict:
    if not os.path.exists(RULES_FILE):
        save_rules(DEFAULT_RULES)
        return DEFAULT_RULES
    try:
        with open(RULES_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return DEFAULT_RULES


def save_rules(rules: dict):
    with open(RULES_FILE, "w") as f:
        json.dump(rules, f, indent=2)


# ── Reports ───────────────────────────────────────────────────────

def generate_report() -> dict:
    """
    Generate a summary report of all users.
    Shows: total users, users over limit today, average usage, top offenders.
    """
    users_data  = get_all_users()
    rules       = get_rules()
    danger_secs = rules["global_danger_hours"] * 3600

    total_users    = len(users_data)
    over_limit     = [u for u in users_data if u["today_seconds"] >= danger_secs]
    at_risk        = [u for u in users_data if u["status"] == "warning"]
    healthy        = [u for u in users_data if u["status"] == "safe"]

    avg_today = (
        sum(u["today_seconds"] for u in users_data) // total_users
        if total_users else 0
    )

    return {
        "date":           str(date.today()),
        "total_users":    total_users,
        "over_limit":     len(over_limit),
        "at_risk":        len(at_risk),
        "healthy":        len(healthy),
        "avg_today_h":    avg_today // 3600,
        "avg_today_m":    (avg_today % 3600) // 60,
        "top_offenders":  over_limit[:5],   # top 5 highest usage
        "all_users":      users_data,
    }


def export_report_txt() -> str:
    """Export report as a plain text string (can be saved to file)."""
    r    = generate_report()
    lines = [
        f"=== Digital Detox — Admin Report ===",
        f"Date: {r['date']}",
        f"",
        f"Total Users:     {r['total_users']}",
        f"Over Limit:      {r['over_limit']}",
        f"At Risk:         {r['at_risk']}",
        f"Healthy:         {r['healthy']}",
        f"Average Today:   {r['avg_today_h']}h {r['avg_today_m']}m",
        f"",
        f"--- Top Users by Screen Time Today ---",
    ]
    for u in r["all_users"][:10]:
        lines.append(
            f"  {u['name']:20s}  {u['today_h']}h {u['today_m']}m  "
            f"[{u['status'].upper()}]  streak={u['streak']}d"
        )
    return "\n".join(lines)
