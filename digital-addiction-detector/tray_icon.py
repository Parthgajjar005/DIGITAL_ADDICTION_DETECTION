"""
System tray icon — keeps the app alive in the background.
Right-click menu: Open Dashboard, Pause/Resume, Quit.
"""

import threading
import pystray
from PIL import Image, ImageDraw


def _make_icon_image(color="#7B7BFF") -> Image.Image:
    """Draw a simple brain/shield icon as the tray image."""
    size = 64
    img  = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer circle
    draw.ellipse([4, 4, 60, 60], fill=color)

    # Inner white "D" letter
    draw.ellipse([18, 16, 46, 48], fill="white")
    draw.ellipse([22, 20, 40, 44], fill=color)

    return img


class TrayApp:
    def __init__(self, on_open, on_quit, on_pause_resume):
        self._on_open         = on_open
        self._on_quit         = on_quit
        self._on_pause_resume = on_pause_resume
        self._paused          = False
        self._icon            = None

    def start(self):
        """Run tray icon in a background thread."""
        t = threading.Thread(target=self._run, daemon=True)
        t.start()

    def _run(self):
        img  = _make_icon_image()
        menu = pystray.Menu(
            pystray.MenuItem("📊 Open Dashboard", self._open, default=True),
            pystray.MenuItem("⏸ Pause Tracking",  self._pause_resume),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("❌ Quit",            self._quit),
        )
        self._icon = pystray.Icon(
            name="DigitalDetox",
            icon=img,
            title="Digital Detox — Running",
            menu=menu,
        )
        self._icon.run()

    def _open(self, icon, item):
        self._on_open()

    def _pause_resume(self, icon, item):
        self._paused = not self._paused
        label = "▶ Resume Tracking" if self._paused else "⏸ Pause Tracking"
        # Rebuild menu with updated label
        icon.menu = pystray.Menu(
            pystray.MenuItem("📊 Open Dashboard",  self._open, default=True),
            pystray.MenuItem(label,                self._pause_resume),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("❌ Quit",             self._quit),
        )
        self._on_pause_resume(self._paused)

    def _quit(self, icon, item):
        icon.stop()
        self._on_quit()

    def update_title(self, text: str):
        if self._icon:
            self._icon.title = text

    def notify(self, title: str, message: str):
        """Show a system tray notification bubble."""
        if self._icon:
            try:
                self._icon.notify(message, title)
            except Exception:
                pass  # Some platforms don't support notify
