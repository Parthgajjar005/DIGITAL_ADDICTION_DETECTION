# notifications.py
# OS-level push notifications — motivational, not just alerts.
# Plyer se kaam karta hai — Android, iOS, Windows, macOS, Linux sab pe.

from plyer import notification
from motivations import get_motivational_alert, get_praise_notification


def send_motivational_alert(hours_reached: float, total_seconds: int, user_tasks: list = None):
    """
    Sirf alert nahi — ek motivational message bhi bhejo.
    Quote, sticker, time-based nudge, aur task reminder sab include hai.
    """
    alert   = get_motivational_alert(hours_reached, user_tasks)
    h       = int(total_seconds // 3600)
    m       = int((total_seconds % 3600) // 60)

    # Title alag hoga urgency ke hisaab se
    if alert["urgency"] == "gentle":
        title = f"{alert['sticker']} 1 Ghanta Ho Gaya!"
    elif alert["urgency"] == "warning":
        title = f"{alert['sticker']} 2 Ghante — Break Lo!"
    else:
        title = f"🚨 {h}h {m}m — Zaroor Ruko!"

    # Body mein quote + task reminder
    body_parts = [
        f'"{alert["quote"]}"',
        "",
        alert["message"],
    ]
    if alert["task"]:
        body_parts.append("")
        body_parts.append(alert["task"])

    body = "\n".join(body_parts)

    try:
        notification.notify(
            title    = title,
            message  = body,
            app_name = "Digital Detox",
            timeout  = 12,
        )
    except Exception as e:
        print(f"[Notification] Could not send: {e}")


def send_praise_notification(streak: int):
    """
    Din ke end mein positive reinforcement — jab user limit ke andar raha.
    Ye notification user ko reward karta hai, punish nahi.
    """
    praise = get_praise_notification()
    try:
        notification.notify(
            title    = f"{praise['sticker']} Aaj Ka Goal Complete!",
            message  = f"{praise['quote']}\n\n🔥 {streak} din ki streak chal rahi hai!",
            app_name = "Digital Detox",
            timeout  = 10,
        )
    except Exception as e:
        print(f"[Notification] Praise notification failed: {e}")
