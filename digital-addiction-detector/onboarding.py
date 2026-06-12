# onboarding.py
# The habit quiz shown to new users after registration.
# 6 questions about their phone habits → computes a risk score
# → recommends personalised screen time limits.

# Each question has:
#   id      — unique key
#   text    — the question
#   emoji   — shown big above the question
#   options — list of answer choices
#   weights — score added for each option (0 = healthy, 3 = addicted)

QUESTIONS = [
    {
        "id":      "q1",
        "text":    "How many hours do you typically spend on your phone per day?",
        "emoji":   "📱",
        "options": ["Less than 2 hours", "2–4 hours", "4–6 hours", "More than 6 hours"],
        "weights": [0, 1, 2, 3],
    },
    {
        "id":      "q2",
        "text":    "Do you check your phone first thing in the morning?",
        "emoji":   "🌅",
        "options": ["Never", "Sometimes", "Usually", "Always — it's the first thing I do"],
        "weights": [0, 1, 2, 3],
    },
    {
        "id":      "q3",
        "text":    "Do you feel anxious or restless when you can't use your phone?",
        "emoji":   "😰",
        "options": ["Not at all", "A little bit", "Quite often", "Very often"],
        "weights": [0, 1, 2, 3],
    },
    {
        "id":      "q4",
        "text":    "Does using your phone affect your sleep?",
        "emoji":   "😴",
        "options": ["Never", "Rarely", "Sometimes", "Yes, I scroll until I fall asleep"],
        "weights": [0, 1, 2, 3],
    },
    {
        "id":      "q5",
        "text":    "Do you use your phone during meals or conversations?",
        "emoji":   "🍽️",
        "options": ["Never", "Rarely", "Often", "Almost always"],
        "weights": [0, 1, 2, 3],
    },
    {
        "id":      "q6",
        "text":    "What is your main goal with this app?",
        "emoji":   "🎯",
        "options": ["Just curious", "Reduce usage a little", "Serious reduction", "Full digital detox"],
        "weights": [0, 1, 2, 3],
    },
]


def compute_profile(answers: list) -> dict:
    """
    Takes a list of chosen option indices (one per question)
    and returns a profile dict with:
      - risk level (Low / Moderate / High / Critical)
      - recommended warning and danger hour thresholds
      - a personalised message
    """
    # Add up the score from each answer
    score     = sum(QUESTIONS[i]["weights"][answers[i]] for i in range(len(answers)))
    max_score = sum(max(q["weights"]) for q in QUESTIONS)
    ratio     = score / max_score   # 0.0 → 1.0

    # Map score ratio to risk level and recommended limits
    if ratio < 0.25:
        risk      = "Low"
        warn_h    = 3.0
        danger_h  = 5.0
        message   = "You have healthy digital habits! Keep it up 🌟"
        color     = "#4CAF50"
    elif ratio < 0.5:
        risk      = "Moderate"
        warn_h    = 2.0
        danger_h  = 3.0
        message   = "Some habits to watch. Small changes make a big difference 💪"
        color     = "#FFB74D"
    elif ratio < 0.75:
        risk      = "High"
        warn_h    = 1.5
        danger_h  = 2.5
        message   = "Your screen time is affecting your wellbeing. Let's fix that 🔧"
        color     = "#FF7043"
    else:
        risk      = "Critical"
        warn_h    = 1.0
        danger_h  = 2.0
        message   = "Digital addiction is real. This app will help you take back control 🚀"
        color     = "#EF5350"

    return {
        "score":         score,
        "max_score":     max_score,
        "risk":          risk,
        "risk_color":    color,
        "warning_hours": warn_h,
        "danger_hours":  danger_h,
        "message":       message,
        "answers":       answers,
    }
