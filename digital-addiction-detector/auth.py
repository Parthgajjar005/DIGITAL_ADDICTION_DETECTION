# auth.py
# Handles user registration and login.
# Passwords are hashed with bcrypt so they're never stored in plain text.

import json
import os
import bcrypt

USERS_FILE = os.path.join(os.path.dirname(__file__), "users.json")


def _load() -> dict:
    """Load all users from the JSON file."""
    if not os.path.exists(USERS_FILE):
        return {}
    try:
        with open(USERS_FILE, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}


def _save(data: dict):
    with open(USERS_FILE, "w") as f:
        json.dump(data, f, indent=2)


def register(username: str, password: str, name: str) -> tuple:
    """
    Create a new user account.
    Returns (True, "success message") or (False, "error message").
    """
    username = username.strip().lower()

    # Basic validation
    if not username or not password or not name.strip():
        return False, "All fields are required."
    if len(username) < 3:
        return False, "Username must be at least 3 characters."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."

    users = _load()
    if username in users:
        return False, "Username already taken."

    # Hash the password before saving — never store plain text passwords
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    users[username] = {
        "name":      name.strip(),
        "password":  hashed,
        "onboarded": False,   # will be True after the habit quiz
        "profile":   {}
    }
    _save(users)
    return True, "Account created successfully!"


def login(username: str, password: str) -> tuple:
    """
    Verify username and password.
    Returns (True, "message", user_dict) or (False, "message", {}).
    """
    username = username.strip().lower()
    users    = _load()

    if username not in users:
        return False, "Username not found.", {}

    user = users[username]

    # Check password against the stored hash
    if not bcrypt.checkpw(password.encode(), user["password"].encode()):
        return False, "Incorrect password.", {}

    return True, f"Welcome back, {user['name']}!", user


def mark_onboarded(username: str, profile: dict):
    """
    Save the user's habit quiz results and mark them as onboarded.
    The profile contains their risk level and recommended screen time limits.
    """
    username = username.strip().lower()
    users    = _load()
    if username in users:
        users[username]["onboarded"] = True
        users[username]["profile"]   = profile
        _save(users)


def get_user(username: str) -> dict:
    """Get a user's full data by username."""
    return _load().get(username.strip().lower(), {})
