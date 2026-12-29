"""Windows playback protection. Never send input to, or change, a user's game."""
from __future__ import annotations

import ctypes as ct
from ctypes import wintypes as wt
from dataclasses import dataclass
import os
import subprocess
import time


class CapturePaused(RuntimeError):
    """Unwind the owned SC2 context so the GPU is released."""


NO_SCREEN = "Rendering paused. Connect the second display, then retry."
GAME = "Rendering paused for gameplay. Retry when you’re finished."
UNKNOWN = "Rendering paused. Windows could not confirm the display or game state."
# Keep matches protected during Alt+Tab, loading and champion selection.
GAMES = frozenset({
    "sc2.exe", "sc2_x64.exe", "league of legends.exe", "leagueclient.exe",
    "leagueclientux.exe", "valorant-win64-shipping.exe", "overwatch.exe",
    "cs2.exe", "dota2.exe", "fortniteclient-win64-shipping.exe",
    "starcraft.exe", "heroesofthestorm_x64.exe", "wow.exe",
})


@dataclass(frozen=True)
class Display:
    name: str
    area: tuple[int, int, int, int]
    primary: bool

    def place(self, width, height):
        left, top, right, bottom = self.area
        if self.primary or right-left < width or bottom-top < height:
            raise CapturePaused(NO_SCREEN)
        return left+(right-left-width)//2, top+(bottom-top-height)//2


class MonitorInfo(ct.Structure):
    _fields_ = [("size", wt.DWORD), ("bounds", wt.RECT), ("work", wt.RECT),
                ("flags", wt.DWORD), ("name", wt.WCHAR * 32)]


def displays():
    user = ct.WinDLL("user32")
    found = []

    @ct.WINFUNCTYPE(wt.BOOL, wt.HANDLE, wt.HDC, ct.POINTER(wt.RECT), wt.LPARAM)
    def visit(handle, _dc, _rect, _data):
        info = MonitorInfo()
        info.size = ct.sizeof(info)
        if not user.GetMonitorInfoW(wt.HANDLE(handle), ct.byref(info)):
            return False
        r = info.work
        found.append(Display(info.name, (r.left, r.top, r.right, r.bottom), bool(info.flags & 1)))
        return True

    if not user.EnumDisplayMonitors(None, None, visit, 0):
        raise OSError("Monitor enumeration failed")
    return found


def secondary():
    try:
        candidates = [d for d in displays() if not d.primary]
    except OSError as exc:
        raise CapturePaused(UNKNOWN) from exc
    if not candidates:
        raise CapturePaused(NO_SCREEN)
    return min(candidates, key=lambda d: (not d.name.endswith("DISPLAY2"), d.name))


class ProcessEntry(ct.Structure):
    _fields_ = [("size", wt.DWORD), ("usage", wt.DWORD), ("pid", wt.DWORD),
                ("heap", ct.c_size_t), ("module", wt.DWORD), ("threads", wt.DWORD),
                ("parent", wt.DWORD), ("priority", wt.LONG), ("flags", wt.DWORD),
                ("name", wt.WCHAR * 260)]


def _known_game(own_pid):
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    kernel.CreateToolhelp32Snapshot.restype = wt.HANDLE
    snapshot = kernel.CreateToolhelp32Snapshot(2, 0)  # TH32CS_SNAPPROCESS
    if snapshot == ct.c_void_p(-1).value:
        raise OSError("Process snapshot unavailable")
    handle = wt.HANDLE(snapshot)
    entry = ProcessEntry()
    entry.size = ct.sizeof(entry)
    try:
        if not kernel.Process32FirstW(handle, ct.byref(entry)):
            raise OSError("Process list unavailable")
        while True:
            if entry.pid != own_pid and entry.name.casefold() in GAMES:
                return True
            if not kernel.Process32NextW(handle, ct.byref(entry)):
                if ct.get_last_error() != 18:  # ERROR_NO_MORE_FILES
                    raise OSError("Incomplete process list")
                return False
    finally:
        kernel.CloseHandle(handle)


def _window_state(own_pid, screen):
    # Do not read window titles, keyboard state, screen pixels or game memory.
    state = wt.DWORD()
    if ct.WinDLL("shell32").SHQueryUserNotificationState(ct.byref(state)) != 0:
        raise OSError("Windows notification state unavailable")
    if state.value in (1, 3, 4, 7):  # Locked, Direct3D, presentation or quiet app mode
        raise CapturePaused(GAME)
    user = ct.WinDLL("user32")
    dwm = ct.WinDLL("dwmapi")
    user.GetShellWindow.restype = wt.HWND
    user.MonitorFromWindow.restype = wt.HANDLE
    shell = user.GetShellWindow()
    reason = []

    @ct.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def visit(hwnd, _):
        handle = wt.HWND(hwnd)
        if hwnd == shell or not user.IsWindowVisible(handle) or user.IsIconic(handle):
            return True
        pid = wt.DWORD()
        if not user.GetWindowThreadProcessId(handle, ct.byref(pid)):
            return True
        if pid.value == os.getpid():
            return True
        if pid.value != own_pid:
            name = ct.create_unicode_buffer(128)
            user.GetClassNameW(handle, name, len(name))
            if name.value in {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}:
                return True
            cloaked = wt.DWORD()
            if not dwm.DwmGetWindowAttribute(handle, 14, ct.byref(cloaked), ct.sizeof(cloaked)) and cloaked.value:
                return True
        r = wt.RECT()
        if not user.GetWindowRect(handle, ct.byref(r)):
            reason.append(UNKNOWN)
        elif pid.value == own_pid:
            x, y, right, bottom = screen.area
            if not (x <= r.left < r.right <= right and y <= r.top < r.bottom <= bottom):
                reason.append(NO_SCREEN)
        else:
            # A borderless game can still be running when Coach has focus.
            info = MonitorInfo()
            info.size = ct.sizeof(info)
            monitor = user.MonitorFromWindow(handle, 2)
            if not user.GetMonitorInfoW(wt.HANDLE(monitor), ct.byref(info)):
                reason.append(UNKNOWN)
            else:
                b = info.bounds
                if ((r.left, r.top, r.right, r.bottom) == (b.left, b.top, b.right, b.bottom)
                        or (not user.IsZoomed(handle) and r.left <= b.left and r.top <= b.top
                            and r.right >= b.right and r.bottom >= b.bottom)):
                    reason.append(GAME)
        return True

    if not user.EnumWindows(visit, 0):
        raise OSError("Window enumeration failed")
    if reason:
        raise CapturePaused(reason[0])


def check(screen, own_pid=None):
    try:
        if secondary() != screen:
            raise CapturePaused(NO_SCREEN)
        if _known_game(own_pid):
            raise CapturePaused(GAME)
        _window_state(own_pid, screen)
    except OSError as exc:
        raise CapturePaused(UNKNOWN) from exc


def launch_options(size):
    if os.name != "nt":
        return None, {}
    screen = secondary()
    # Leave room for SC2's native title bar and border.
    position = screen.place(size[0] + 40, size[1] + 80)
    check(screen)
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 4  # SW_SHOWNOACTIVATE
    return screen, dict(window_loc=position, startupinfo=startup)


class WatchedController:
    """Check at engine calls, throttled to avoid scanning Windows every frame."""
    def __init__(self, controller, screen, pid):
        if not pid:
            raise CapturePaused(UNKNOWN)
        self.controller, self.screen, self.pid = controller, screen, pid
        self.next_check = 0
        self.check()

    def check(self):
        now = time.monotonic()
        if now >= self.next_check:
            check(self.screen, self.pid)
            self.next_check = now + .4

    def step(self, count):
        while count > 0:
            self.check()
            self.controller.step(min(112, count))
            count -= 112

    def __getattr__(self, name):
        self.check()
        return getattr(self.controller, name)
