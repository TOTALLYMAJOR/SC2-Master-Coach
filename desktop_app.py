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


def main() -> None:
    configure_launch_context()
    try:
        local = LocalServer()
    except OSError as error:
        message = (
            f"SC2 Master Coach could not open its local port ({DESKTOP_PORT}). "
            "Close any other SC2 Master Coach window or application using that port, then reopen it."
        )
        if os.name == "nt":
            ctypes.windll.user32.MessageBoxW(None, message, APP_TITLE, 0x10)
        raise SystemExit(message) from error
    atexit.register(local.stop)
    local.start()

    webview.create_window(
        APP_TITLE,
        local.url,
        width=DEFAULT_WIDTH,
        height=DEFAULT_HEIGHT,
        min_size=(1050, 700),
        resizable=True,
        fullscreen=False,
        confirm_close=True,
        background_color="#02070b",
    )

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
