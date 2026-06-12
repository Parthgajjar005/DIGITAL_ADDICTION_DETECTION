"""
Flask API server for Digital Detox.
Serves static files + REST endpoints.
App-level tracking via AppUsageTracker (win32).
"""

import os
import threading
from datetime import datetime
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

import auth
import storage
from tracker import ScreenTimeTracker
from app_tracker import AppUsageTracker
from onboarding import QUESTIONS, compute_profile

app = Flask(__name__, static_folder="web", static_url_path="")
CORS(app)

# Per-user session trackers
_session_trackers: dict[str, ScreenTimeTracker] = {}
_app_trackers:     dict[str, AppUsageTracker]   = {}

# Tray reference (injected by run.py)
_tray = None

def set_tray(tray):
    global _tray
    _tray = tray


def _alert_handler(username: str):
    """Returns a callback for AppUsageTracker alerts."""
    def _cb(app_name: str, seconds: int, level: int):
        h = seconds // 3600
        m = (seconds % 3600) // 60
        if app_name == "__global__":
            title = "⚠️ Screen Time Warning" if level == 1 else "🚨 High Screen Time Alert"
            msg   = f"Total today: {h}h {m}m"
        else:
            title = f"{'⚠️' if level == 1 else '🚨'} {app_name} limit reached"
            msg   = f"You've used {app_name} for {h}h {m}m today."
        if _tray:
            _tray.notify(title, msg)
    return _cb


def _get_session_tracker(username: str) -> ScreenTimeTracker:
    if username not in _session_trackers:
        t = ScreenTimeTracker(username=username)
        t.start()
        _session_trackers[username] = t
    return _session_trackers[username]


def _get_app_tracker(username: str) -> AppUsageTracker:
    if username not in _app_trackers:
        t = AppUsageTracker(username=username, alert_callback=_alert_handler(username))
        t.start()
        _app_trackers[username] = t
    return _app_trackers[username]


# ── Static ────────────────────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory("web", "index.html")


# ── Auth ──────────────────────────────────────────────────────────

@app.route("/api/register", methods=["POST"])
def api_register():
    d = request.json
    ok, msg = auth.register(d.get("username",""), d.get("password",""), d.get("name",""))
    return jsonify({"ok": ok, "message": msg})


@app.route("/api/login", methods=["POST"])
def api_login():
    d = request.json
    ok, msg, user = auth.login(d.get("username",""), d.get("password",""))
    if ok:
        uname = d["username"].strip().lower()
        st = _get_session_tracker(uname)
        at = _get_app_tracker(uname)
        profile = user.get("profile", {})
        if profile:
            wh = profile.get("warning_hours", 2)
            dh = profile.get("danger_hours",  4)
            st.set_thresholds(wh, dh)
            at.set_global_thresholds(wh, dh)
    return jsonify({
        "ok": ok, "message": msg,
        "user": {
            "name":      user.get("name",""),
            "onboarded": user.get("onboarded", False),
            "profile":   user.get("profile", {}),
        } if ok else {}
    })


@app.route("/api/logout", methods=["POST"])
def api_logout():
    d = request.json
    uname = d.get("username","").strip().lower()
    for store in (_session_trackers, _app_trackers):
        if uname in store:
            store[uname].stop()
            del store[uname]
    return jsonify({"ok": True})


# ── Onboarding ────────────────────────────────────────────────────

@app.route("/api/questions")
def api_questions():
    return jsonify(QUESTIONS)


@app.route("/api/onboarding/complete", methods=["POST"])
def api_onboarding_complete():
    d = request.json
    uname   = d.get("username","").strip().lower()
    answers = d.get("answers", [])
    profile = compute_profile(answers)
    auth.mark_onboarded(uname, profile)
    wh, dh = profile["warning_hours"], profile["danger_hours"]
    _get_session_tracker(uname).set_thresholds(wh, dh)
    _get_app_tracker(uname).set_global_thresholds(wh, dh)
    return jsonify({"ok": True, "profile": profile})


# ── Status (session + app usage combined) ─────────────────────────

@app.route("/api/status")
def api_status():
    uname = request.args.get("user","").strip().lower()
    if not uname:
        return jsonify({"error": "no user"}), 400

    st = _get_session_tracker(uname)
    at = _get_app_tracker(uname)

    # Use app tracker total as the authoritative "today" number
    app_total = at.get_total_today()
    total     = max(app_total, st.get_today_total())
    session   = st.get_session_time()
    streak    = storage.get_streak(uname)
    limit     = st.danger_threshold
    warn      = st.warning_threshold

    # Top apps
    top_apps = [
        {"name": name, "seconds": secs}
        for name, secs in at.get_top_apps(5)
    ]

    h = datetime.now().hour
    if   5 <= h < 12: greeting = "Good morning"
    elif 12 <= h < 17: greeting = "Good afternoon"
    elif 17 <= h < 21: greeting = "Good evening"
    else:              greeting = "Good night"

    # Update tray tooltip
    th = total // 3600
    tm = (total % 3600) // 60
    if _tray:
        _tray.update_title(f"Digital Detox — {th}h {tm}m today")

    return jsonify({
        "total":    total,
        "session":  session,
        "status":   at.get_status(),
        "progress": min(total / limit * 100, 100) if limit else 0,
        "streak":   streak,
        "limit":    limit,
        "warning":  warn,
        "greeting": greeting,
        "top_apps": top_apps,
    })


@app.route("/api/history")
def api_history():
    uname  = request.args.get("user","").strip().lower()
    weekly = storage.get_weekly_log(uname)
    streak = storage.get_streak(uname)
    total_secs  = sum(s for _, s in weekly)
    days_active = sum(1 for _, s in weekly if s > 0) or 1
    avg = total_secs // days_active

    # Today's top apps
    at       = _get_app_tracker(uname)
    top_apps = [{"name": n, "seconds": s} for n, s in at.get_top_apps(5)]

    return jsonify({
        "weekly":     [{"day": d, "seconds": s} for d, s in weekly],
        "streak":     streak,
        "avg_seconds": avg,
        "top_apps":   top_apps,
    })


@app.route("/api/break", methods=["POST"])
def api_break():
    d     = request.json
    uname = d.get("username","").strip().lower()
    action = d.get("action","stop")
    for store in (_session_trackers, _app_trackers):
        if uname in store:
            if action == "stop":
                store[uname].stop()
            else:
                store[uname].start()
    return jsonify({"ok": True})


@app.route("/api/settings", methods=["POST"])
def api_settings():
    d     = request.json
    uname = d.get("username","").strip().lower()
    w     = float(d.get("warning_hours", 2))
    dh    = float(d.get("danger_hours",  4))
    if uname in _session_trackers:
        _session_trackers[uname].set_thresholds(w, dh)
    if uname in _app_trackers:
        _app_trackers[uname].set_global_thresholds(w, dh)
    user    = auth.get_user(uname)
    profile = user.get("profile", {})
    profile["warning_hours"] = w
    profile["danger_hours"]  = dh
    auth.mark_onboarded(uname, profile)
    return jsonify({"ok": True})


@app.route("/api/app_limit", methods=["POST"])
def api_app_limit():
    d     = request.json
    uname = d.get("username","").strip().lower()
    aname = d.get("app_name","")
    hours = float(d.get("hours", 1))
    if uname in _app_trackers:
        _app_trackers[uname].set_app_limit(aname, hours)
    return jsonify({"ok": True})


def run_server(port=5000):
    app.run(port=port, debug=False, use_reloader=False)
