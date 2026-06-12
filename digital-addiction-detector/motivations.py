# motivations.py
# Smart motivational content for alerts.
# Har alert ke saath ek motivational quote, sticker emoji, aur
# time-based message diya jaata hai — sirf alert nahi, samjhana bhi hai.

import random
from datetime import datetime


# ── Motivational quotes (Hindi + English mix) ────────────────────
# Har ek quote ke saath ek "sticker" emoji bhi hai
QUOTES = [
    ("🌱", "Ek chota kadam bhi sahi direction mein bahut bada hota hai."),
    ("🔥", "Your future self is watching you right now. Make them proud."),
    ("🧠", "Phone rakh do, apna dimag kholo. Asli duniya zyada interesting hai."),
    ("⭐", "Jo log apna time control karte hain, woh apni zindagi control karte hain."),
    ("🌅", "Subah ki taazgi screen se nahi, khuli hawa se milti hai."),
    ("💪", "Discipline is choosing between what you want now and what you want most."),
    ("🎯", "Focus on your goals, not your phone. Goals don't scroll."),
    ("🌿", "Nature mein 10 minute = 1 ghante ki screen se zyada refreshing."),
    ("📚", "Ek page padhna ek reel dekhne se 10 guna zyada valuable hai."),
    ("🏃", "Uth, thoda chal. Tera body bhi tujhse baat karna chahta hai."),
    ("💡", "Great ideas come when you're NOT looking at a screen."),
    ("🤝", "Kisi se baat karo — real conversation, not a chat bubble."),
    ("🌙", "Raat ko phone band karo. Neend teri sabse badi superpower hai."),
    ("🎨", "Creativity needs boredom. Give your mind some empty space."),
    ("❤️", "Jo log tujhse pyaar karte hain, woh screen nahi — tujhe dekhna chahte hain."),
    ("🏆", "Winners control their distractions. You can too."),
    ("🌊", "Scroll karna ek wave hai — isme doob mat, uske upar chal."),
    ("🦋", "Transformation starts the moment you put the phone down."),
    ("☀️", "Aaj ka din ek baar aayega. Screen pe waste mat karo."),
    ("🎵", "Kuch sunna hai? Apne dil ki awaaz suno — wo bhi kuch kehna chahta hai."),
]

# ── Time-based gentle nudges ──────────────────────────────────────
# Din ke alag alag waqt pe alag message
TIME_MESSAGES = {
    "morning": [
        "Subah ka waqt bahut precious hai — phone rakh ke kuch productive karo! ☀️",
        "Good morning! Aaj ka pehla ghanta screen-free raho — dekho kya hota hai 🌅",
        "Subah uthke phone dekhna teri energy drain karta hai. Pehle paani piyo! 💧",
    ],
    "afternoon": [
        "Dopahar ho gayi — thoda break lo, bahar dekho, aankhein rest karo 👀",
        "Lunch ke baad walk karo, phone mat dekho. Digestion bhi better hogi! 🚶",
        "Afternoon slump? Phone nahi, 5 min ki neend ya walk try karo 😴",
    ],
    "evening": [
        "Shaam ka waqt family ke liye hai — phone rakh do, unse baat karo 🏠",
        "Din bhar kaam kiya — ab screen se door raho, relax karo properly 🌆",
        "Evening walk pe jao bina phone ke — aaj ka best decision hoga ye 🌇",
    ],
    "night": [
        "Raat ko screen dekhna neend kharab karta hai — phone band karo 🌙",
        "Kal ke liye energy chahiye? Abhi phone rakh do aur so jao 😴",
        "Blue light teri neend ka dushman hai. Phone ko charger pe lagao, khud so jao 💤",
    ],
}

# ── Task reminder templates ───────────────────────────────────────
# Jab user ke tasks hain, toh unhe yaad dilao
TASK_REMINDERS = [
    "📋 Yaad hai? Tumhara ek kaam abhi bhi pending hai!",
    "✅ Phone rakh ke pehle apna task complete karo — phir relax karo.",
    "🎯 Tera goal tujhe yaad kar raha hai. Phone baad mein, kaam pehle!",
    "📝 To-do list check kiya? Ek kaam karo, phir phone use karo.",
    "⏰ Productive time waste mat karo — ek task complete karo abhi!",
]

# ── Positive reinforcement (jab user limit ke andar ho) ──────────
PRAISE_MESSAGES = [
    ("🏆", "Zabardast! Aaj tu apni limit ke andar hai. Keep it up!"),
    ("⭐", "Wah! Screen time control mein hai — tu champion hai!"),
    ("🔥", "Streak chal rahi hai! Aaj bhi limit ke andar reh — tu kar sakta hai!"),
    ("💪", "Proud of you! Phone use kam karna easy nahi — par tu kar raha hai!"),
    ("🌟", "Amazing progress! Teri digital detox journey sahi track pe hai."),
]


def get_time_of_day() -> str:
    """Din ka waqt batao — morning, afternoon, evening, ya night."""
    h = datetime.now().hour
    if 5  <= h < 12: return "morning"
    if 12 <= h < 17: return "afternoon"
    if 17 <= h < 21: return "evening"
    return "night"


def get_motivational_alert(hours_reached: float, user_tasks: list = None) -> dict:
    """
    Ek complete motivational alert banao.

    hours_reached — kitne ghante ho gaye (1, 2, ya 3)
    user_tasks    — user ke pending tasks ki list (optional)

    Returns a dict with:
        sticker   — big emoji
        quote     — motivational line
        message   — time-based nudge
        task      — task reminder (if tasks exist)
        urgency   — 'gentle', 'warning', ya 'urgent'
    """
    sticker, quote = random.choice(QUOTES)
    time_key       = get_time_of_day()
    message        = random.choice(TIME_MESSAGES[time_key])

    # Task reminder — agar user ke tasks hain toh unhe yaad dilao
    task = None
    if user_tasks and len(user_tasks) > 0:
        pending = [t for t in user_tasks if not t.get("done", False)]
        if pending:
            task_name = random.choice(pending)["name"]
            task = f"📋 Yaad hai? '{task_name}' abhi bhi pending hai!"
        else:
            task = random.choice(TASK_REMINDERS)
    else:
        task = random.choice(TASK_REMINDERS)

    # Urgency level based on hours
    if hours_reached <= 1:
        urgency = "gentle"
    elif hours_reached <= 2:
        urgency = "warning"
    else:
        urgency = "urgent"

    return {
        "sticker":  sticker,
        "quote":    quote,
        "message":  message,
        "task":     task,
        "urgency":  urgency,
        "hours":    hours_reached,
    }


def get_praise_notification() -> dict:
    """
    End of day mein positive reinforcement — jab user limit ke andar raha.
    """
    sticker, quote = random.choice(PRAISE_MESSAGES)
    return {"sticker": sticker, "quote": quote}
