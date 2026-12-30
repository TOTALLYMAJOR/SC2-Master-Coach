from __future__ import annotations

import atexit
import ctypes
import socket
import threading
import os
import sys
from pathlib import Path

import webview
from waitress import create_server

from app import app
from master_intel import resume_pending_renders
import play_guard


APP_TITLE = "SC2 Master Coach"
DEFAULT_ROUTE = "/"
DEFAULT_WIDTH = 1560
DEFAULT_HEIGHT = 980
# WebView storage is scoped to the full origin, including the port.
DESKTOP_PORT = 47632


def storage_directory() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home()))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    path = base / "SC2 Master Coach"
    path.mkdir(parents=True, exist_ok=True)
    return path


class LocalServer:
    def __init__(self) -> None:
        self.port = DESKTOP_PORT
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            if os.name == "nt":
                listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            else:
                listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("127.0.0.1", self.port))
            self.server = create_server(app, sockets=[listener], threads=6)
        except BaseException:
            listener.close()
            raise
        self.thread = threading.Thread(
            target=self.server.run,
            name="sc2-master-coach-local-server",
            daemon=True,
        )

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}{DEFAULT_ROUTE}"

    def start(self) -> None:
        self.thread.start()

    def stop(self) -> None:
        try:
            self.server.close()
        except Exception:
            pass


def configure_launch_context() -> None:
    # The NSIS installer associates .SC2Replay with this executable. When a
    # replay path is passed on launch, Master Intel consumes the local launch
    # context and opens the persisted replay review.
    for arg in sys.argv[1:]:
        candidate = Path(arg.strip('"')).expanduser()
        if candidate.suffix.lower() == ".sc2replay" and candidate.exists():
            app.config["OPEN_REPLAY_PATH"] = str(candidate.resolve())
            break


def _window_options():
    if os.name != "nt":
        return dict(width=DEFAULT_WIDTH, height=DEFAULT_HEIGHT)
    screen = play_guard.secondary()
    left, top, right, bottom = screen.area
    width = min(DEFAULT_WIDTH, right-left-32)
    height = min(DEFAULT_HEIGHT, bottom-top-48)
    if width < 1050 or height < 700:
        raise play_guard.CapturePaused(play_guard.NO_SCREEN)
    x, y = screen.place(width, height)
    return dict(x=x, y=y, width=width, height=height, focus=False)


def _protect_display(window):
    """Keep the WinForms window off the game display, including hot unplug."""
    import time
    user = ctypes.windll.user32
    hwnd = ctypes.c_void_p(window.native.Handle.ToInt64())
    # Start without focus. Restore normal click/keyboard behavior once shown.
    window.focus = True
    style = user.GetWindowLongW(hwnd, -20)
    user.SetWindowLongW(hwnd, -20, style & ~0x08000000)
    while user.IsWindow(hwnd):
        try:
            screen = play_guard.secondary()
            r = ctypes.wintypes.RECT()
            if not user.IsIconic(hwnd) and user.GetWindowRect(hwnd, ctypes.byref(r)):
                left, top, right, bottom = screen.area
                if not (left <= r.left and r.right <= right and top <= r.top and r.bottom <= bottom):
                    # A maximized window extends a few invisible border pixels.
                    if user.IsZoomed(hwnd) and left <= (r.left+r.right)//2 < right and top <= (r.top+r.bottom)//2 < bottom:
                        time.sleep(1)
                        continue
                    width, height = min(right-left,r.right-r.left), min(bottom-top,r.bottom-r.top)
                    x, y = screen.place(width, height)
                    user.SetWindowPos(hwnd, None, x, y, width, height, 0x14)  # no activation or z-order change
        except play_guard.CapturePaused:
            if not user.IsIconic(hwnd):
                user.ShowWindowAsync(hwnd, 7)  # SW_SHOWMINNOACTIVE
        time.sleep(1)


def main() -> None:
    configure_launch_context()
    try:
        local = LocalServer()
    except OSError as error:
        message = (
            f"SC2 Master Coach could not open its local port ({DESKTOP_PORT}). "
            "Close any other SC2 Master Coach window or application using that port, then reopen it."
        )
        raise SystemExit(message) from error
    try:
        options = _window_options()
    except play_guard.CapturePaused:
        local.stop()
        return  # Never show a fallback window or error dialog on the game monitor.
    atexit.register(local.stop)
    local.start()

    window = webview.create_window(
        APP_TITLE,
        local.url,
        **options,
        min_size=(1050, 700),
        resizable=True,
        fullscreen=False,
        confirm_close=True,
        background_color="#02070b",
    )

    if os.name == "nt":
        window.events.shown += lambda: threading.Thread(target=_protect_display, args=(window,), daemon=True).start()
        window.events.shown += lambda: resume_pending_renders(app)
    try:
        webview.start(
            debug=False,
            private_mode=False,
            storage_path=str(storage_directory()),
        )
    finally:
        local.stop()


if __name__ == "__main__":
    main()
