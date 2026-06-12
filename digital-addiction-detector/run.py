"""
Digital Detox — Native App Entry Point
- Starts Flask server in background thread
- Opens pywebview native window (no browser chrome)
- Runs pystray tray icon (background, minimize to tray)
- Tracks foreground apps via win32 APIs
"""

import threading
import time
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

import webview
from server import run_server, set_tray
from tray_icon import TrayApp

PORT   = 5000
URL    = f"http://localhost:{PORT}"
_win   = None   # pywebview window reference


def start_server():
    run_server(PORT)


def show_window():
    """Bring the webview window to front, or create it if hidden."""
    global _win
    if _win:
        try:
            _win.show()
            _win.restore()
        except Exception:
            pass


def hide_window():
    global _win
    if _win:
        try:
            _win.hide()
        except Exception:
            pass


def quit_app():
    global _win
    if _win:
        try:
            _win.destroy()
        except Exception:
            pass
    os._exit(0)


def on_pause_resume(paused: bool):
    # Pause/resume is handled server-side via /api/break
    pass


def main():
    global _win

    # 1. Start Flask in background
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()

    # Wait for Flask to be ready
    import urllib.request
    for _ in range(20):
        try:
            urllib.request.urlopen(URL, timeout=1)
            break
        except Exception:
            time.sleep(0.3)

    # 2. Start tray icon
    tray = TrayApp(
        on_open=show_window,
        on_quit=quit_app,
        on_pause_resume=on_pause_resume,
    )
    set_tray(tray)
    tray.start()

    # 3. Create native webview window
    _win = webview.create_window(
        title="Digital Detox",
        url=URL,
        width=420,
        height=800,
        resizable=True,
        min_size=(380, 600),
        background_color="#08081a",
        # Hide default title bar for cleaner look
        frameless=False,
        easy_drag=False,
        on_top=False,
        confirm_close=False,
    )

    # Intercept close → minimize to tray instead of quitting
    def on_closing():
        hide_window()
        tray.notify(
            "Digital Detox",
            "Still tracking in the background. Click the tray icon to reopen."
        )
        return False   # prevent actual close

    _win.events.closing += on_closing

    # 4. Start webview (blocks main thread)
    webview.start(debug=False)


if __name__ == "__main__":
    main()
