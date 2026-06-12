# main.py — Digital Detox Mobile App
# Built with Kivy + KivyMD. Runs on Android, iOS, Windows, macOS, Linux.
#
# Flow: Login/Register → Habit Quiz (first time) → Results → Dashboard
# Timer counts UP from 00:00:00. Alerts fire at 1h, 2h, 3h.

import os, sys, random
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))

from kivy.lang import Builder
from kivy.clock import Clock
from kivy.utils import get_color_from_hex
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label as KLabel
from kivy.uix.button import Button
from kivy.graphics import Color, RoundedRectangle

from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.screenmanager import MDScreenManager
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton

from kivy.core.text import LabelBase

import auth, storage
from tracker import ScreenTimeTracker
from notifications import send_motivational_alert, send_praise_notification
from onboarding import QUESTIONS, compute_profile
from motivations import get_motivational_alert
from predictor import ScreenTimePredictor
import admin as admin_module

# Desktop preview size (ignored on real phone)
Window.size = (400, 720)
Window.clearcolor = get_color_from_hex("#08081A")

# Load all KV layout files
_UI = os.path.join(os.path.dirname(__file__), "ui")
for _n in ["login","register","onboarding","result","dashboard","history","settings","tasks","admin"]:
    Builder.load_file(os.path.join(_UI, f"{_n}.kv"))

# Create default admin account on startup
admin_module.ensure_admin_exists()

# Wellness tips shown on dashboard (rotate every 25s)
TIPS = [
    ("💡", "Try the 20-20-20 rule: every 20 min, look 20 feet away for 20 seconds."),
    ("📵", "Put your phone face-down during meals to reduce temptation."),
    ("🎨", "Replace scrolling time with a creative hobby — drawing, music, writing."),
    ("🌙", "Charge your phone outside the bedroom for better sleep quality."),
    ("🧘", "5 minutes of mindful breathing beats 5 minutes of mindless scrolling."),
    ("👥", "Be present in conversations — your attention is a gift to others."),
    ("⏰", "Set a phone curfew: no screens 1 hour before bed."),
    ("🚶", "A short walk without your phone resets your mind better than any app."),
    ("🔕", "Turn off non-essential notifications — your focus will thank you."),
    ("📚", "Replace one social media session with 10 pages of a book."),
]

STATUS_COLORS = {"safe": "#4CAF50", "warning": "#FFB74D", "danger": "#EF5350"}
STATUS_LABELS = {"safe": "● Healthy", "warning": "⚠  Warning", "danger": "🚨 Danger"}


def get_greeting():
    h = datetime.now().hour
    if 5  <= h < 12: return "Good morning"
    if 12 <= h < 17: return "Good afternoon"
    if 17 <= h < 21: return "Good evening"
    return "Good night"


# ── Screen classes (one per KV file) ─────────────────────────────
class LoginScreen(MDScreen):      pass
class RegisterScreen(MDScreen):   pass
class OnboardingScreen(MDScreen): pass
class ResultScreen(MDScreen):     pass
class DashboardScreen(MDScreen):  pass
class HistoryScreen(MDScreen):    pass
class SettingsScreen(MDScreen):   pass
class TasksScreen(MDScreen):      pass
class AdminScreen(MDScreen):      pass


# ── Bar chart for history screen ──────────────────────────────────
class BarChart(BoxLayout):
    """Draws a vertical bar chart. Each bar = one day's screen time."""

    def __init__(self, data, limit_seconds, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.spacing     = 8
        self.padding     = [4, 4, 4, 4]
        self._data       = data
        self._limit      = max(limit_seconds, 1)
        self.bind(size=self._build, pos=self._build)

    def _build(self, *_):
        self.clear_widgets()
        if not self._data:
            return
        max_val = max((s for _, s in self._data), default=1) or self._limit

        for label, seconds in self._data:
            col = BoxLayout(orientation="vertical", spacing=2)

            # Value text above bar
            h, m = seconds // 3600, (seconds % 3600) // 60
            val_lbl = KLabel(
                text=f"{h}h" if h else (f"{m}m" if m else "—"),
                font_size="10sp",
                color=get_color_from_hex("#9090CC"),
                size_hint_y=None, height=16, halign="center"
            )
            val_lbl.bind(size=lambda w, s: setattr(w, "text_size", s))

            # Colored bar
            bar_area  = BoxLayout()
            bar_color = (
                "#EF5350" if seconds >= self._limit else
                "#FFB74D" if seconds >= self._limit * 0.5 else "#7B7BFF"
            )
            bar = BoxLayout(
                size_hint=(1, seconds / max_val),
                pos_hint={"center_x": 0.5, "y": 0}
            )
            with bar.canvas.before:
                Color(*get_color_from_hex(bar_color))
                bar._rect = RoundedRectangle(pos=bar.pos, size=bar.size, radius=[4,4,0,0])
            bar.bind(
                pos=lambda w, v: setattr(w._rect, "pos", v),
                size=lambda w, v: setattr(w._rect, "size", v),
            )
            bar_area.add_widget(bar)

            # Day label below bar
            day_lbl = KLabel(
                text=label, font_size="11sp",
                color=get_color_from_hex("#E0E0FF"),
                size_hint_y=None, height=18, halign="center"
            )
            day_lbl.bind(size=lambda w, s: setattr(w, "text_size", s))

            col.add_widget(val_lbl)
            col.add_widget(bar_area)
            col.add_widget(day_lbl)
            self.add_widget(col)


# ── Quiz option button ────────────────────────────────────────────
class OptionButton(Button):
    """Answer option for the habit quiz. Highlights purple when selected."""

    def __init__(self, text, index, on_select, **kwargs):
        super().__init__(**kwargs)
        self.text              = f"  {text}"
        self.index             = index
        self._on_select        = on_select
        self.size_hint_y       = None
        self.height            = 52
        self.background_normal = ""
        self.background_color  = get_color_from_hex("#1E1E3A")
        self.color             = get_color_from_hex("#CCCCEE")
        self.font_size         = "14sp"
        self.halign            = "left"
        self.bind(on_release=lambda *_: self._on_select(self.index, self))

    def set_selected(self, selected):
        self.background_color = get_color_from_hex("#7B7BFF" if selected else "#1E1E3A")
        self.color            = get_color_from_hex("#FFFFFF" if selected else "#CCCCEE")


# ════════════════════════════════════════════════════════════════
# MAIN APP
# ════════════════════════════════════════════════════════════════

class DigitalDetoxApp(MDApp):

    def build(self):
        self.theme_cls.theme_style     = "Dark"
        self.theme_cls.primary_palette = "DeepPurple"

# Register emoji font
        font_path = os.path.join(os.path.dirname(__file__), 'fonts', 'NotoColorEmoji.ttf')
        if os.path.exists(font_path):
            LabelBase.register(name='NotoColorEmoji', fn_regular=font_path)
            print(f"Emoji font registered: {font_path}")

        # App-wide state
        self.current_user      = None   # logged-in username
        self.current_user_data = {}
        self.tracker           = None   # ScreenTimeTracker instance
        self.notifications_on  = True
        self._active_dialog    = None
        self._tip_index        = 0

        # User's task list — stored in memory, saved to auth profile
        # Format: [{"name": "Read 10 pages", "done": False}, ...]
        self.user_tasks = []

        # Quiz state
        self._quiz_step    = 0
        self._quiz_answers = []
        self._quiz_btns    = []
        self._quiz_profile = {}

        sm = MDScreenManager()
        for name, cls in [
            ("login",      LoginScreen),
            ("register",   RegisterScreen),
            ("onboarding", OnboardingScreen),
            ("result",     ResultScreen),
            ("dashboard",  DashboardScreen),
            ("history",    HistoryScreen),
            ("settings",   SettingsScreen),
            ("tasks",      TasksScreen),
            ("admin",      AdminScreen),
        ]:
            sm.add_widget(cls(name=name))
        return sm

    def on_start(self):
        self.root.current = "login"

    def on_stop(self):
        # Save screen time when app closes
        if self.tracker:
            self.tracker.stop()

    # ── AUTH ─────────────────────────────────────────────────────

    def do_login(self):
        scr      = self.root.get_screen("login")
        username = scr.ids.username_field.text.strip()
        password = scr.ids.password_field.text

        ok, msg, user_data = auth.login(username, password)
        if not ok:
            scr.ids.error_label.text = msg
            return

        scr.ids.error_label.text   = ""
        self.current_user          = username.lower()
        self.current_user_data     = user_data

        # Admin goes to admin panel, regular user goes to dashboard/quiz
        if admin_module.is_admin(self.current_user):
            self._launch_admin()
            return

        # New user → quiz, returning user → dashboard
        if not user_data.get("onboarded", False):
            self._start_quiz()
        else:
            self._load_user_tasks()
            self._launch_dashboard(user_data.get("profile", {}))

    def do_register(self):
        scr      = self.root.get_screen("register")
        name     = scr.ids.name_field.text.strip()
        username = scr.ids.username_field.text.strip()
        password = scr.ids.password_field.text
        confirm  = scr.ids.confirm_field.text

        if password != confirm:
            scr.ids.error_label.text = "Passwords do not match."
            return

        ok, msg = auth.register(username, password, name)
        scr.ids.error_label.text = "" if ok else msg
        if ok:
            _, _, user_data        = auth.login(username, password)
            self.current_user      = username.lower()
            self.current_user_data = user_data
            self._load_user_tasks()
            self._start_quiz()

    def do_logout(self):
        self._dismiss_dialog()
        if self.tracker:
            self.tracker.stop()
            self.tracker = None
        if hasattr(self, "_ui_clock"):  self._ui_clock.cancel()
        if hasattr(self, "_tip_clock"): self._tip_clock.cancel()
        self.current_user      = None
        self.current_user_data = {}
        scr = self.root.get_screen("login")
        scr.ids.username_field.text = ""
        scr.ids.password_field.text = ""
        scr.ids.error_label.text    = ""
        self.root.current = "login"

    def go_login(self):    self.root.current = "login"
    def go_register(self): self.root.current = "register"

    # ── QUIZ ─────────────────────────────────────────────────────

    def _start_quiz(self):
        self._quiz_step    = 0
        self._quiz_answers = [-1] * len(QUESTIONS)
        self.root.current  = "onboarding"
        self._render_question(0)

    def _render_question(self, step):
        scr   = self.root.get_screen("onboarding")
        q     = QUESTIONS[step]
        total = len(QUESTIONS)

        scr.ids.step_label.text     = f"Question {step + 1} of {total}"
        scr.ids.quiz_progress.value = int((step + 1) / total * 100)
        scr.ids.q_emoji.text        = q["emoji"]
        scr.ids.q_text.text         = q["text"]
        scr.ids.back_btn.disabled   = (step == 0)
        scr.ids.next_btn.disabled   = (self._quiz_answers[step] == -1)
        scr.ids.next_btn.text       = "See My Results 🎯" if step == total - 1 else "Next →"

        box = scr.ids.options_box
        box.clear_widgets()
        self._quiz_btns = []

        for i, opt in enumerate(q["options"]):
            btn = OptionButton(text=opt, index=i, on_select=self._on_option_selected)
            if self._quiz_answers[step] == i:
                btn.set_selected(True)
            box.add_widget(btn)
            self._quiz_btns.append(btn)

    def _on_option_selected(self, index, btn):
        self._quiz_answers[self._quiz_step] = index
        for b in self._quiz_btns:
            b.set_selected(b.index == index)
        self.root.get_screen("onboarding").ids.next_btn.disabled = False

    def quiz_next(self):
        if self._quiz_answers[self._quiz_step] == -1:
            return
        if self._quiz_step < len(QUESTIONS) - 1:
            self._quiz_step += 1
            self._render_question(self._quiz_step)
        else:
            self._show_quiz_result()

    def quiz_back(self):
        if self._quiz_step > 0:
            self._quiz_step -= 1
            self._render_question(self._quiz_step)

    def _show_quiz_result(self):
        profile = compute_profile(self._quiz_answers)
        self._quiz_profile = profile
        scr = self.root.get_screen("result")
        scr.ids.risk_label.text         = profile["risk"]
        scr.ids.risk_label.color        = get_color_from_hex(profile["risk_color"])
        scr.ids.risk_bar.value          = int(profile["score"] / profile["max_score"] * 100)
        scr.ids.score_label.text        = f"Score: {profile['score']} / {profile['max_score']}"
        scr.ids.message_label.text      = profile["message"]
        scr.ids.warn_limit_label.text   = f"{profile['warning_hours']:.1f} hours"
        scr.ids.danger_limit_label.text = f"{profile['danger_hours']:.1f} hours"
        self.root.current = "result"

    def finish_onboarding(self):
        auth.mark_onboarded(self.current_user, self._quiz_profile)
        self.current_user_data = auth.get_user(self.current_user)
        self._launch_dashboard(self._quiz_profile)

    def retake_quiz(self):
        self.go_dashboard()
        self._start_quiz()

    # ── DASHBOARD ────────────────────────────────────────────────

    def _launch_dashboard(self, profile):
        warn_h   = profile.get("warning_hours", 2.0)
        danger_h = profile.get("danger_hours",  3.0)

        # Create tracker — timer starts from 0 (+ any time already logged today)
        self.tracker = ScreenTimeTracker(
            username       = self.current_user,
            alert_callback = self._on_alert,
        )
        self.tracker.set_limits(warn_h, danger_h)
        self.tracker.start()

        # Create ML predictor — runs once on launch
        self.predictor = ScreenTimePredictor(
            username              = self.current_user,
            danger_limit_seconds  = int(danger_h * 3600),
        )
        # Run prediction in background so it doesn't block UI
        import threading
        threading.Thread(target=self._run_ml_prediction, daemon=True).start()

        # Sync settings sliders
        s = self.root.get_screen("settings")
        s.ids.warning_slider.value = warn_h
        s.ids.danger_slider.value  = danger_h
        s.ids.warning_val.text     = f"{warn_h:.1f}h"
        s.ids.danger_val.text      = f"{danger_h:.1f}h"
        s.ids.account_label.text   = f"👤  Logged in as: {self.current_user}"

        # Update UI every second
        self._ui_clock  = Clock.schedule_interval(self._update_dashboard_ui, 1)
        # Rotate tips every 25 seconds
        self._tip_clock = Clock.schedule_interval(self._rotate_tip, 25)

        self._update_greeting()
        self.root.current = "dashboard"

    def _update_dashboard_ui(self, dt):
        """Called every second — updates the live timer and all stats."""
        if not self.tracker:
            return

        dash    = self.root.get_screen("dashboard")
        total   = self.tracker.get_today_total()
        session = self.tracker.get_session_seconds()
        status  = self.tracker.get_status()
        limit   = self.tracker.danger_hour * 3600

        # Big timer counting up from 00:00:00
        dash.ids.time_label.text = self.tracker.format_time(total)

        # Show PAUSED label when on break
        if self.tracker.is_paused():
            dash.ids.status_label.text  = "⏸  Paused"
            dash.ids.status_label.color = get_color_from_hex("#7070AA")
            return   # don't update other fields while paused

        # Session time (this session only, shown as mm:ss or h:mm)
        sm = session // 60
        ss = session % 60
        sh = sm // 60
        sm = sm % 60
        dash.ids.session_label.text = f"{sh}:{sm:02d}" if sh else f"{sm}:{ss:02d}"

        # Status badge (green / orange / red)
        color = STATUS_COLORS[status]
        dash.ids.status_label.text  = STATUS_LABELS[status]
        dash.ids.status_label.color = get_color_from_hex(color)

        # Progress bar fills toward the danger limit
        dash.ids.progress_bar.value = self.tracker.get_progress_pct()

        # Daily limit label
        lh = int(limit // 3600)
        lm = int((limit % 3600) // 60)
        dash.ids.limit_label.text = f"{lh}h" if not lm else f"{lh}h {lm}m"

        # Streak
        dash.ids.streak_label.text = f"{storage.get_streak(self.current_user)} days"

        # Dynamic insight text based on how close to the limit
        pct = self.tracker.get_progress_pct()
        if pct >= 100:    insight = "Limit reached. Please take a real break now 🛑"
        elif pct >= 75:   insight = "Almost at your limit! Step away soon 🚨"
        elif pct >= 50:   insight = "Halfway there — stay mindful 👀"
        elif pct >= 25:   insight = "Good pace. Keep it balanced 💪"
        else:             insight = "You're doing great today! 🌟"
        dash.ids.insight_label.text = insight

    def _update_greeting(self):
        dash = self.root.get_screen("dashboard")
        name = self.current_user_data.get("name", self.current_user)
        dash.ids.greeting_label.text = f"{get_greeting()} 👋"
        dash.ids.name_label.text     = name

    def _rotate_tip(self, dt):
        """Cycle through wellness tips on the dashboard."""
        self._tip_index = (self._tip_index + 1) % len(TIPS)
        emoji, text = TIPS[self._tip_index]
        dash = self.root.get_screen("dashboard")
        dash.ids.tip_emoji.text = emoji
        dash.ids.tip_label.text = text

    def _run_ml_prediction(self):
        """
        Runs scikit-learn prediction in a background thread.
        Updates the ML card on the dashboard once done.
        Uses LinearRegression on the last 7 days of screen time data.
        """
        try:
            result = self.predictor.train_and_predict()
            # Update UI on main thread
            Clock.schedule_once(lambda dt: self._update_ml_card(result))
        except Exception as e:
            print(f"[ML] Prediction error: {e}")

    def _update_ml_card(self, result: dict):
        """Update the ML prediction card on the dashboard."""
        try:
            dash = self.root.get_screen("dashboard")
            dash.ids.ml_emoji.text = result["emoji"]
            dash.ids.ml_label.text = result["message"]

            # Color the label based on risk
            color_map = {
                "will_exceed": "#EF5350",
                "at_risk":     "#FFB74D",
                "on_track":    "#4CAF50",
                "unknown":     "#7070AA",
            }
            color = color_map.get(result["risk"], "#AAAACC")
            dash.ids.ml_label.color = get_color_from_hex(color)
        except Exception:
            pass

    # ── ALERTS ───────────────────────────────────────────────────

    def _on_alert(self, hours_reached, total_seconds):
        """
        Called by the tracker when the user crosses 1h, 2h, or 3h.
        Sends a motivational OS notification + shows rich in-app dialog.
        """
        if self.notifications_on:
            send_motivational_alert(hours_reached, total_seconds, self.user_tasks)
        # Show dialog on the main thread (tracker runs on a background thread)
        Clock.schedule_once(
            lambda dt: self._show_motivational_dialog(hours_reached, total_seconds)
        )

    def _show_motivational_dialog(self, hours_reached, total_seconds):
        """
        Rich alert dialog with BIG sticker emoji + motivational quote.
        Shows differently based on how much screen time has been used.
        """
        alert = get_motivational_alert(hours_reached, self.user_tasks)
        h     = total_seconds // 3600
        m     = (total_seconds % 3600) // 60

        # Pick a big reaction emoji based on urgency
        reaction_emojis = {
            "gentle":  ["😊", "🌱", "👀", "💭", "🌤️"],
            "warning": ["😬", "⚠️", "🙈", "😅", "🤔"],
            "urgent":  ["😱", "🚨", "😰", "🛑", "💀"],
        }
        big_emoji = random.choice(reaction_emojis[alert["urgency"]])

        # Title with sticker
        if alert["urgency"] == "gentle":
            title = f"{big_emoji}  1 Hour Screen Time!"
        elif alert["urgency"] == "warning":
            title = f"{big_emoji}  2 Hours — Take a Break!"
        else:
            title = f"{big_emoji}  {h}h {m}m — Seriously, Stop!"

        # Body: big sticker + quote + time nudge + task
        body = (
            f"{alert['sticker']}  {alert['sticker']}  {alert['sticker']}\n\n"
            f'"{alert["quote"]}"\n\n'
            f'{alert["message"]}'
        )
        if alert["task"]:
            body += f'\n\n{alert["task"]}'

        self._dismiss_dialog()
        self._active_dialog = MDDialog(
            title=title,
            text=body,
            buttons=[
                MDFlatButton(
                    text="DISMISS",
                    on_release=lambda x: self._dismiss_dialog()
                ),
                MDFlatButton(
                    text="TAKE BREAK 🌿",
                    on_release=lambda x: self.take_break()
                ),
            ],
        )
        self._active_dialog.open()

    def _dismiss_dialog(self):
        if self._active_dialog:
            self._active_dialog.dismiss()
            self._active_dialog = None

    # ── BREAK ────────────────────────────────────────────────────

    def take_break(self):
        """
        Pause tracking.
        The timer FREEZES — it will not count while on break.
        When user resumes, counting continues from where it stopped.
        """
        self._dismiss_dialog()
        if self.tracker:
            self.tracker.stop()   # this now correctly freezes the time

        # Update the break button text to show paused state
        try:
            dash = self.root.get_screen("dashboard")
            dash.ids.break_btn.text = "▶   Resume Tracking"
            dash.ids.break_btn.md_bg_color = get_color_from_hex("#2A4A2A")
        except Exception:
            pass

        dlg = MDDialog(
            title="Break Time 🌿",
            text="Great choice! Step away, stretch, and rest your eyes.\n\nTimer is PAUSED — it won't count while you rest.",
            buttons=[
                MDFlatButton(
                    text="RESUME",
                    on_release=lambda x: self._resume_tracking(dlg)
                )
            ],
        )
        dlg.open()

    def _resume_tracking(self, dlg):
        """Resume tracking — timer continues from where it paused."""
        dlg.dismiss()
        if self.tracker:
            self.tracker.start()   # resets session_start, continues from base_today

        # Restore break button
        try:
            dash = self.root.get_screen("dashboard")
            dash.ids.break_btn.text = "🌿   Take a Break Now"
            dash.ids.break_btn.md_bg_color = get_color_from_hex("#7B7BFF")
        except Exception:
            pass

    # ── NAVIGATION ───────────────────────────────────────────────

    def go_dashboard(self): self.root.current = "dashboard"
    def go_settings(self):  self.root.current = "settings"

    def go_tasks(self):
        """Open the task manager screen."""
        self._refresh_tasks_ui()
        self.root.current = "tasks"

    def go_history(self):
        self._refresh_history()
        self.root.current = "history"

    # ── HISTORY ──────────────────────────────────────────────────

    def _refresh_history(self):
        if not self.current_user:
            return
        hist   = self.root.get_screen("history")
        weekly = storage.get_weekly_log(self.current_user)
        streak = storage.get_streak(self.current_user)

        hist.ids.streak_label.text = f"{streak} day streak"

        # Weekly average (only counting days with data)
        total_secs  = sum(s for _, s in weekly)
        days_active = sum(1 for _, s in weekly if s > 0) or 1
        avg = total_secs // days_active
        hist.ids.avg_label.text = f"{avg // 3600}h {(avg % 3600) // 60}m"

        # Rebuild the bar chart
        container = hist.ids.chart_container
        container.clear_widgets()
        limit = int(self.tracker.danger_hour * 3600) if self.tracker else 10800
        container.add_widget(BarChart(data=weekly, limit_seconds=limit))

    # ── SETTINGS ─────────────────────────────────────────────────

    def update_limits(self):
        """Called when the user moves a slider in settings."""
        s = self.root.get_screen("settings")
        w = s.ids.warning_slider.value
        d = s.ids.danger_slider.value

        # Make sure danger is always higher than warning
        if d <= w:
            d = w + 0.5
            s.ids.danger_slider.value = d

        s.ids.warning_val.text = f"{w:.1f}h"
        s.ids.danger_val.text  = f"{d:.1f}h"

        if self.tracker:
            self.tracker.set_limits(w, d)

        self.notifications_on = s.ids.notif_switch.active

        # Save updated limits to the user's profile
        if self.current_user:
            user    = auth.get_user(self.current_user)
            profile = user.get("profile", {})
            profile["warning_hours"] = w
            profile["danger_hours"]  = d
            auth.mark_onboarded(self.current_user, profile)

    # ── TASKS ─────────────────────────────────────────────────────

    def _load_user_tasks(self):
        """Load tasks from the user's saved profile."""
        user = auth.get_user(self.current_user)
        self.user_tasks = user.get("tasks", [])

    def _save_user_tasks(self):
        """Save tasks back to the user's profile."""
        user = auth.get_user(self.current_user)
        profile = user.get("profile", {})
        # Store tasks in the users.json under the user's entry
        import json, os
        users_file = os.path.join(os.path.dirname(__file__), "users.json")
        try:
            with open(users_file, "r") as f:
                all_users = json.load(f)
            all_users[self.current_user]["tasks"] = self.user_tasks
            with open(users_file, "w") as f:
                json.dump(all_users, f, indent=2)
        except Exception as e:
            print(f"[Tasks] Could not save: {e}")

    def add_task(self):
        """Add a new task from the input field."""
        scr  = self.root.get_screen("tasks")
        name = scr.ids.task_input.text.strip()
        if not name:
            return
        self.user_tasks.append({"name": name, "done": False})
        scr.ids.task_input.text = ""
        self._save_user_tasks()
        self._refresh_tasks_ui()

    def toggle_task(self, index: int):
        """Mark a task as done or undone."""
        if 0 <= index < len(self.user_tasks):
            self.user_tasks[index]["done"] = not self.user_tasks[index]["done"]
            self._save_user_tasks()
            self._refresh_tasks_ui()

    def delete_task(self, index: int):
        """Remove a task from the list."""
        if 0 <= index < len(self.user_tasks):
            self.user_tasks.pop(index)
            self._save_user_tasks()
            self._refresh_tasks_ui()

    def _refresh_tasks_ui(self):
        """Rebuild the task list UI from self.user_tasks."""
        from kivy.uix.boxlayout import BoxLayout as BL
        from kivy.uix.label import Label as KL
        from kivymd.uix.button import MDIconButton

        scr = self.root.get_screen("tasks")
        box = scr.ids.tasks_list
        box.clear_widgets()

        if not self.user_tasks:
            empty = KL(
                text="No tasks yet. Add one above! 📝",
                font_size="14sp",
                color=get_color_from_hex("#7070AA"),
                halign="center",
                size_hint_y=None,
                height=60,
            )
            empty.bind(size=lambda w, s: setattr(w, "text_size", s))
            box.add_widget(empty)
            return

        for i, task in enumerate(self.user_tasks):
            row = BL(
                orientation="horizontal",
                size_hint_y=None,
                height=52,
                spacing=8,
                padding=[8, 4],
            )
            # Canvas background
            from kivy.graphics import Color as KColor, RoundedRectangle as KRR
            with row.canvas.before:
                KColor(*get_color_from_hex("#12122E"))
                row._bg = KRR(pos=row.pos, size=row.size, radius=[10])
            row.bind(
                pos=lambda w, v: setattr(w._bg, "pos", v),
                size=lambda w, v: setattr(w._bg, "size", v),
            )

            # Done/undone icon
            done_icon = "checkbox-marked-circle" if task["done"] else "checkbox-blank-circle-outline"
            done_color = "#4CAF50" if task["done"] else "#7070AA"
            check_btn = MDIconButton(
                icon=done_icon,
                theme_text_color="Custom",
                text_color=get_color_from_hex(done_color),
                size_hint_x=None,
                width=40,
            )
            # Capture index in closure
            check_btn.bind(on_release=lambda btn, idx=i: self.toggle_task(idx))

            # Task name label
            task_lbl = KL(
                text=task["name"],
                font_size="14sp",
                color=get_color_from_hex("#9090CC" if task["done"] else "#E0E0FF"),
                halign="left",
                valign="middle",
            )
            task_lbl.bind(size=lambda w, s: setattr(w, "text_size", s))

            # Delete button
            del_btn = MDIconButton(
                icon="trash-can-outline",
                theme_text_color="Custom",
                text_color=get_color_from_hex("#EF5350"),
                size_hint_x=None,
                width=40,
            )
            del_btn.bind(on_release=lambda btn, idx=i: self.delete_task(idx))

            row.add_widget(check_btn)
            row.add_widget(task_lbl)
            row.add_widget(del_btn)
            box.add_widget(row)


    # ── ADMIN ─────────────────────────────────────────────────────

    def _launch_admin(self):
        """Load and show the admin dashboard."""
        self._refresh_admin()
        self.root.current = "admin"

    def _refresh_admin(self):
        """Rebuild the admin screen with latest data."""
        report = admin_module.generate_report()
        rules  = admin_module.get_rules()
        scr    = self.root.get_screen("admin")

        # Stats
        scr.ids.stat_total.text   = str(report["total_users"])
        scr.ids.stat_over.text    = str(report["over_limit"])
        scr.ids.stat_healthy.text = str(report["healthy"])

        # Rules sliders
        scr.ids.rule_warning.value     = rules["global_warning_hours"]
        scr.ids.rule_danger.value      = rules["global_danger_hours"]
        scr.ids.rule_warning_val.text  = f"{rules['global_warning_hours']:.1f}h"
        scr.ids.rule_danger_val.text   = f"{rules['global_danger_hours']:.1f}h"

        # User list
        self._rebuild_user_list(report["all_users"])

    def _rebuild_user_list(self, users_data: list):
        """Draw each user as a card in the admin user list."""
        from kivy.uix.boxlayout import BoxLayout as BL
        from kivy.uix.label import Label as KL
        from kivymd.uix.button import MDIconButton

        scr = self.root.get_screen("admin")
        box = scr.ids.users_list
        box.clear_widgets()

        STATUS_COLORS = {"safe": "#4CAF50", "warning": "#FFB74D", "danger": "#EF5350"}

        if not users_data:
            lbl = KL(
                text="No users registered yet.",
                font_size="13sp",
                color=get_color_from_hex("#7070AA"),
                halign="center",
                size_hint_y=None, height=50,
            )
            lbl.bind(size=lambda w, s: setattr(w, "text_size", s))
            box.add_widget(lbl)
            return

        for u in users_data:
            from kivy.graphics import Color as KC, RoundedRectangle as KRR
            row = BL(orientation="vertical", size_hint_y=None, height=72,
                     padding=[10, 6], spacing=2)
            with row.canvas.before:
                KC(*get_color_from_hex("#12122E"))
                row._bg = KRR(pos=row.pos, size=row.size, radius=[12])
            row.bind(
                pos=lambda w, v: setattr(w._bg, "pos", v),
                size=lambda w, v: setattr(w._bg, "size", v),
            )

            # Top row: name + status + time
            top = BL(orientation="horizontal", size_hint_y=None, height=28)
            name_lbl = KL(
                text=f"{u['name']} (@{u['username']})",
                font_size="13sp", bold=True,
                color=get_color_from_hex("#E0E0FF"),
                halign="left",
            )
            name_lbl.bind(size=lambda w, s: setattr(w, "text_size", s))

            status_color = STATUS_COLORS.get(u["status"], "#7070AA")
            time_lbl = KL(
                text=f"{u['today_h']}h {u['today_m']}m",
                font_size="13sp", bold=True,
                color=get_color_from_hex(status_color),
                halign="right",
            )
            time_lbl.bind(size=lambda w, s: setattr(w, "text_size", s))
            top.add_widget(name_lbl)
            top.add_widget(time_lbl)

            # Bottom row: risk + streak + delete button
            bot = BL(orientation="horizontal", size_hint_y=None, height=24)
            info_lbl = KL(
                text=f"Risk: {u['risk']}  •  Streak: {u['streak']}d  •  Limit: {u['danger_hours']}h",
                font_size="11sp",
                color=get_color_from_hex("#7070AA"),
                halign="left",
            )
            info_lbl.bind(size=lambda w, s: setattr(w, "text_size", s))

            del_btn = MDIconButton(
                icon="trash-can-outline",
                theme_text_color="Custom",
                text_color=get_color_from_hex("#EF5350"),
                size_hint_x=None, width=36,
            )
            uname = u["username"]
            del_btn.bind(on_release=lambda btn, un=uname: self._admin_delete_user(un))

            bot.add_widget(info_lbl)
            bot.add_widget(del_btn)

            row.add_widget(top)
            row.add_widget(bot)
            box.add_widget(row)

    def _admin_delete_user(self, username: str):
        """Admin deletes a user after confirmation."""
        self._dismiss_dialog()
        self._active_dialog = MDDialog(
            title="Delete User",
            text=f"Delete account '{username}'? This cannot be undone.",
            buttons=[
                MDFlatButton(text="CANCEL",
                             on_release=lambda x: self._dismiss_dialog()),
                MDFlatButton(text="DELETE",
                             on_release=lambda x: self._confirm_delete(username)),
            ],
        )
        self._active_dialog.open()

    def _confirm_delete(self, username: str):
        self._dismiss_dialog()
        admin_module.delete_user(username)
        self._refresh_admin()
        showToast = lambda msg: None  # simple feedback via refresh

    def admin_update_rules(self):
        """Called when admin moves the global limit sliders."""
        scr = self.root.get_screen("admin")
        w   = scr.ids.rule_warning.value
        d   = scr.ids.rule_danger.value
        scr.ids.rule_warning_val.text = f"{w:.1f}h"
        scr.ids.rule_danger_val.text  = f"{d:.1f}h"
        rules = admin_module.get_rules()
        rules["global_warning_hours"] = w
        rules["global_danger_hours"]  = d
        admin_module.save_rules(rules)

    def admin_export_report(self):
        """Export a text report and show it in a dialog."""
        report_text = admin_module.export_report_txt()
        # Save to file
        report_path = os.path.join(os.path.dirname(__file__), "admin_report.txt")
        with open(report_path, "w") as f:
            f.write(report_text)

        self._dismiss_dialog()
        self._active_dialog = MDDialog(
            title="Report Exported",
            text=f"Report saved to:\nadmin_report.txt\n\n{report_text[:300]}...",
            buttons=[
                MDFlatButton(text="OK", on_release=lambda x: self._dismiss_dialog()),
            ],
        )
        self._active_dialog.open()


if __name__ == "__main__":
    DigitalDetoxApp().run()
