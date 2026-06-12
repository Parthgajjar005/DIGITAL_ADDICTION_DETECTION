# predictor.py
# ML-based screen time predictor using scikit-learn.
#
# What it does:
#   - Looks at the user's last 7 days of screen time data
#   - Uses a Linear Regression model to predict today's likely total
#   - If prediction is HIGH, sends a proactive alert BEFORE the limit is hit
#   - This is real ML — not just if/else rules
#
# Library used: scikit-learn (LinearRegression)

import numpy as np
from sklearn.linear_model import LinearRegression

import storage


class ScreenTimePredictor:
    """
    Predicts today's screen time using the last 7 days as training data.
    Uses scikit-learn's LinearRegression model.

    How it works:
      - X (features) = [day_index, hour_of_day, day_of_week]
      - y (target)   = screen time in seconds for that day
      - Trains on historical data, predicts today's likely total
      - Returns a risk level: 'on_track', 'at_risk', or 'will_exceed'
    """

    def __init__(self, username: str, danger_limit_seconds: int):
        self.username      = username
        self.limit         = danger_limit_seconds
        self.model         = LinearRegression()
        self._trained      = False
        self.prediction    = 0
        self.confidence    = 0.0

    def train_and_predict(self) -> dict:
        """
        Train the model on historical data and predict today's total.
        Returns a dict with prediction, risk level, and a message.
        """
        weekly = storage.get_weekly_log(self.username)

        # Need at least 3 days of data to make a meaningful prediction
        data_points = [(i, secs) for i, (_, secs) in enumerate(weekly) if secs > 0]

        if len(data_points) < 3:
            return self._not_enough_data()

        # Build feature matrix X and target vector y
        # Feature: day index (0=6 days ago, 6=today)
        # Target: screen time in seconds
        X = np.array([[dp[0]] for dp in data_points], dtype=float)
        y = np.array([dp[1]   for dp in data_points], dtype=float)

        # Train the linear regression model
        self.model.fit(X, y)
        self._trained = True

        # Predict for today (index 6 = most recent day)
        today_index     = np.array([[6.0]])
        predicted_secs  = float(self.model.predict(today_index)[0])
        predicted_secs  = max(0, predicted_secs)   # can't be negative
        self.prediction = int(predicted_secs)

        # Calculate R² score as confidence (how well the model fits)
        if len(data_points) >= 3:
            self.confidence = max(0.0, float(self.model.score(X, y)))

        return self._build_result(predicted_secs)

    def _build_result(self, predicted_secs: float) -> dict:
        """Build the result dict with risk level and message."""
        h = int(predicted_secs // 3600)
        m = int((predicted_secs % 3600) // 60)
        limit_h = self.limit // 3600

        pct = predicted_secs / self.limit * 100 if self.limit else 0

        if pct >= 100:
            risk    = "will_exceed"
            emoji   = "🚨"
            message = (
                f"ML Prediction: You're likely to use {h}h {m}m today — "
                f"that's OVER your {limit_h}h limit! "
                f"Start reducing now."
            )
        elif pct >= 75:
            risk    = "at_risk"
            emoji   = "⚠️"
            message = (
                f"ML Prediction: You might reach {h}h {m}m today — "
                f"close to your {limit_h}h limit. "
                f"Be mindful this afternoon."
            )
        else:
            risk    = "on_track"
            emoji   = "✅"
            message = (
                f"ML Prediction: You're on track for about {h}h {m}m today. "
                f"Keep it up!"
            )

        return {
            "predicted_seconds": self.prediction,
            "predicted_h":       h,
            "predicted_m":       m,
            "risk":              risk,
            "emoji":             emoji,
            "message":           message,
            "confidence":        round(self.confidence * 100, 1),
            "pct_of_limit":      round(pct, 1),
        }

    def _not_enough_data(self) -> dict:
        return {
            "predicted_seconds": 0,
            "predicted_h":       0,
            "predicted_m":       0,
            "risk":              "unknown",
            "emoji":             "📊",
            "message":           "Not enough data yet. Use the app for 3+ days to get ML predictions.",
            "confidence":        0.0,
            "pct_of_limit":      0.0,
        }
