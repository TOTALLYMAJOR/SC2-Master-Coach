"""Windows playback protection. Never send input to, or change, a user's game."""
from __future__ import annotations

import ctypes as ct
from ctypes import wintypes as wt
from dataclasses import dataclass
from contextlib import contextmanager
from threading import Event, Thread, local
import os
import subprocess
import time


_scope = local()


@contextmanager
def recording(stop, report=None):
    """Bind a cancel button to exactly one request, never to another controller."""
    previous = getattr(_scope, "stop", None), getattr(_scope, "report", None)
    _scope.stop, _scope.report = stop, report
    try:
        yield
    finally:
        _scope.stop, _scope.report = previous


def saving():
    """Close the cancel window under the queue lock, before publishing anything."""
    _check_cancelled(getattr(_scope, "stop", None))
    report = getattr(_scope, "report", None)
    if report:
        report("saving")


def _check_cancelled(stop):
    if stop is not None and stop.is_set():
        raise CapturePaused("Preparation stopped.")


class CapturePaused(RuntimeError):
    """Unwind the owned SC2 context so the GPU is released."""


NO_SCREEN = "Rendering paused. Extend the desktop to the second display (DISPLAY2)."
GAME = "Rendering paused for gameplay."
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
        for display in displays():
            if not display.primary and display.name.upper() in ("DISPLAY2", r"\\.\DISPLAY2"):
                return display
    except OSError as exc:
        raise CapturePaused(UNKNOWN) from exc
    raise CapturePaused(NO_SCREEN)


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


def _passive_overlay(style, foreground):
    # A layered, click-through tool window that cannot activate can cover an
    # entire monitor. Still check the foreground window, other windows of its
    # process and the separate game-process and Direct3D probes.
    flags = 0x00080000 | 0x00000020 | 0x00000080 | 0x08000000
    return not foreground and style & flags == flags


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
    user.GetForegroundWindow.restype = wt.HWND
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
            foreground = user.GetForegroundWindow()
            if foreground and _passive_overlay(user.GetWindowLongW(handle, -20), hwnd == foreground):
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
    _check_cancelled(getattr(_scope, "stop", None))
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


def wait_for_clear(cancel, notify):
    """Wait without an engine. A new game, display change or missed probe resets the delay."""
    since = last = screen = None
    while not cancel.wait(2):
        try:
            current, _ = launch_options((640, 480))
        except CapturePaused as exc:
            since = None
            notify(str(exc))
            continue
        now = time.monotonic()
        if since is None or current != screen or now - last > 5:
            since, screen = now, current
        last = now
        if now - since >= 10:
            return True
        notify("Checking for 10 seconds of uninterrupted idle time.")
    return False


class _JobLimits(ct.Structure):
    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION. Only LimitFlags is set.
    _fields_ = [("per_process", ct.c_int64), ("per_job", ct.c_int64),
                ("flags", wt.DWORD), ("minimum", ct.c_size_t), ("maximum", ct.c_size_t),
                ("active", wt.DWORD), ("affinity", ct.c_size_t), ("priority", wt.DWORD),
                ("scheduling", wt.DWORD), ("io", ct.c_uint64 * 6), ("memory", ct.c_size_t * 4)]


@contextmanager
def _owned_job(child):
    """Windows releases exactly the renderer we launched if Coach exits abruptly."""
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = wt.HANDLE
    handle = wt.HANDLE(kernel.CreateJobObjectW(None, None))
    if not handle:
        raise ct.WinError(ct.get_last_error())
    try:
        limits = _JobLimits()
        limits.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not kernel.SetInformationJobObject(handle, 9, ct.byref(limits), ct.sizeof(limits)):
            raise ct.WinError(ct.get_last_error())
        # Use the Popen handle, never a process found by name or a recycled PID.
        if not kernel.AssignProcessToJobObject(handle, wt.HANDLE(int(child._handle))):
            raise ct.WinError(ct.get_last_error())
        yield
    finally:
        kernel.CloseHandle(handle)


@contextmanager
def _watch_startup(screen, child):
    """Protect even the blocking SC2 connect, map-load and replay-rewind calls."""
    stop = Event()
    paused = []
    cancel = getattr(_scope, "stop", None)

    def watch():
        while not stop.wait(.45):
            if child.poll() is not None:
                return
            try:
                _check_cancelled(cancel)
                check(screen, child.pid)
            except CapturePaused as exc:
                paused.append(exc)
                # Make a pending local RPC return. This handle belongs only to
                # the new renderer, never to the player's running game.
                if child.poll() is None:
                    child.terminate()
                return

    watcher = Thread(target=watch, name="SC2 render guard", daemon=True)
    watcher.start()
    try:
        yield
    finally:
        stop.set()
        watcher.join()
        if paused:
            raise paused[0]


@contextmanager
def render_engine(run_config, size, render):
    screen, options = launch_options(size)
    if screen is None:
        with run_config.start(want_rgb=render, window_size=size, **options) as controller:
            yield controller
        return

    from pysc2.lib.remote_controller import RemoteController
    # Acquiring our own child handle before the first RPC also covers startup.
    process = run_config.start(want_rgb=render, window_size=size, connect=False,
                               creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS, **options)
    with process:
        child = getattr(process, "_proc", None)
        if not isinstance(child, subprocess.Popen) or process.host != "127.0.0.1":
            raise RuntimeError("A local, Coach-owned renderer is required.")
        with _owned_job(child), _watch_startup(screen, child):
            controller = RemoteController(process.host, process.port, process)
            try:
                yield WatchedController(controller, screen, child.pid)
            finally:
                try:
                    if child.poll() is None:
                        controller.quit()
                finally:
                    controller.close()


class WatchedController:
    """Check at engine calls, throttled to avoid scanning Windows every frame."""
    def __init__(self, controller, screen, pid):
        if not pid:
            raise CapturePaused(UNKNOWN)
        self.controller, self.screen, self.pid = controller, screen, pid
        self.next_check = 0
        self.check()

    def check(self):
        _check_cancelled(getattr(_scope, "stop", None))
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
