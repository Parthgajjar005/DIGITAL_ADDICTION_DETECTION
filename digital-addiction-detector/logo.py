# logo.py
# Draws the app logo using pure Kivy canvas — no image file needed,
# no emoji font dependency. Works on all platforms including Windows.
#
# Logo design: Purple circle with a white "D" shield shape inside,
# representing "Digital Detox"

from kivy.uix.widget import Widget
from kivy.graphics import (
    Color, Ellipse, RoundedRectangle, Line, Triangle
)
from kivy.utils import get_color_from_hex


class AppLogo(Widget):
    """
    A custom drawn logo widget.
    Draws a glowing purple circle with a stylised phone/shield icon.
    Size is controlled by the parent layout.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *_):
        self.canvas.clear()
        cx = self.x + self.width  / 2
        cy = self.y + self.height / 2
        r  = min(self.width, self.height) / 2 * 0.85  # radius

        with self.canvas:
            # ── Outer glow ring ──────────────────────────────────
            Color(0.48, 0.48, 1.0, 0.18)   # soft purple glow
            Ellipse(
                pos=(cx - r * 1.25, cy - r * 1.25),
                size=(r * 2.5, r * 2.5)
            )

            # ── Main circle background ───────────────────────────
            Color(*get_color_from_hex("#1A1A3E"))
            Ellipse(
                pos=(cx - r, cy - r),
                size=(r * 2, r * 2)
            )

            # ── Circle border ────────────────────────────────────
            Color(*get_color_from_hex("#7B7BFF"))
            Line(
                circle=(cx, cy, r),
                width=2.5
            )

            # ── Phone outline (white rounded rect) ───────────────
            pw = r * 0.45   # phone width
            ph = r * 0.75   # phone height
            Color(1, 1, 1, 0.95)
            Line(
                rounded_rectangle=(
                    cx - pw, cy - ph,
                    pw * 2, ph * 2,
                    pw * 0.2,   # corner radius
                ),
                width=2.2
            )

            # ── Phone screen (small purple rect inside) ──────────
            Color(*get_color_from_hex("#7B7BFF"))
            RoundedRectangle(
                pos=(cx - pw * 0.55, cy - ph * 0.3),
                size=(pw * 1.1, ph * 0.55),
                radius=[pw * 0.1]
            )

            # ── Home button dot at bottom of phone ───────────────
            Color(1, 1, 1, 0.7)
            dot_r = pw * 0.12
            Ellipse(
                pos=(cx - dot_r, cy - ph * 0.72),
                size=(dot_r * 2, dot_r * 2)
            )

            # ── Small "X" / detox cross on screen ────────────────
            Color(1, 1, 1, 0.9)
            lw = 1.8
            arm = pw * 0.18
            mx  = cx
            my  = cy + ph * 0.08
            Line(points=[mx - arm, my - arm, mx + arm, my + arm], width=lw)
            Line(points=[mx + arm, my - arm, mx - arm, my + arm], width=lw)
