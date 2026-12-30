"""No SC2 process or visible window is started by these checks."""
from types import SimpleNamespace as Record
from unittest.mock import Mock

import pytest

import desktop_app
import play_guard as guard

PRIMARY = guard.Display("DISPLAY1", (0, 0, 1920, 1032), True)
SECOND = guard.Display("DISPLAY2", (1920, 0, 3840, 1032), False)


def test_only_inactive_click_through_tool_overlays_are_skipped():
    overlay = 0x082800A8
    assert guard._passive_overlay(overlay, False)
    assert not guard._passive_overlay(overlay, True)
    for bit in (0x80000, 0x20, 0x80, 0x8000000):
        assert not guard._passive_overlay(overlay ^ bit, False)
    assert not guard._passive_overlay(0, False)


def test_watch_cancels_only_its_own_blocked_launch(monkeypatch):
    from threading import Event

    closed = Event()
    owned = Record(pid=134, poll=lambda: None, terminate=closed.set)

    def game(screen, pid):
        assert screen == SECOND and pid == owned.pid
        raise guard.CapturePaused(guard.GAME)

    monkeypatch.setattr(guard, "check", game)
    with pytest.raises(guard.CapturePaused, match="gameplay"):
        with guard._watch_startup(SECOND, owned):
            assert closed.wait(4)


@pytest.mark.skipif(guard.os.name != "nt", reason="Windows process ownership")
def test_renderer_lifetime_ends_with_windows_job():
    import subprocess
    import sys

    # An inert process with no window, socket or game is safe to use as a child.
    child = subprocess.Popen([sys.executable, "-I", "-B", "-c", "import time; time.sleep(15)"],
                             creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        with guard._owned_job(child):
            assert child.poll() is None
        assert child.wait(timeout=4) is not None
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait(timeout=4)


@pytest.fixture
def desktop(monkeypatch):
    screens = [PRIMARY, SECOND]
    monkeypatch.setattr(guard, "displays", lambda: screens)
    monkeypatch.setattr(guard, "os", Record(name="nt", getpid=lambda: 20))
    monkeypatch.setattr(desktop_app, "os", Record(name="nt"))
    monkeypatch.setattr(guard, "subprocess", Record(
        STARTUPINFO=lambda: Record(dwFlags=0), STARTF_USESHOWWINDOW=1))
    monkeypatch.setattr(guard, "_window_state", lambda pid, screen: None)
    monkeypatch.setattr(guard, "_known_game", lambda pid: False)
    return screens


def test_window_positions_only_on_secondary_even_to_left(desktop):
    for x in (1920, -1920):
        desktop[1] = guard.Display("DISPLAY2", (x, 0, x+1920, 1032), False)
        w = desktop_app._window_options()
        assert x <= w["x"] <= x+1920-w["width"] and not w["focus"]
        screen, options = guard.launch_options((640, 480))
        assert screen == desktop[1]
        rx, ry = options["window_loc"]
        assert x <= rx < x+1920-640 and 0 < ry < 1032-480
        assert options["startupinfo"].wShowWindow == 4
    desktop.pop()
    with pytest.raises(guard.CapturePaused, match="second display"):
        desktop_app._window_options()
    with pytest.raises(guard.CapturePaused, match="second display"):
        guard.launch_options((640, 480))


def test_game_blocks_new_work_or_probe_failure(desktop, monkeypatch):
    monkeypatch.setattr(guard, "_known_game", lambda pid: True)
    with pytest.raises(guard.CapturePaused, match="gameplay"):
        guard.launch_options((640, 480))
    monkeypatch.setattr(guard, "_known_game", Mock(side_effect=OSError))
    with pytest.raises(guard.CapturePaused, match="confirm"):
        guard.launch_options((640, 480))


def test_only_display_two_can_host_coach_and_renderer(desktop):
    desktop[1] = guard.Display("DISPLAY3", SECOND.area, False)
    with pytest.raises(guard.CapturePaused):
        desktop_app._window_options()
    with pytest.raises(guard.CapturePaused):
        guard.launch_options((640, 480))
    desktop.append(guard.Display(r"\\.\DISPLAY2", SECOND.area, False))
    assert guard.secondary() == desktop[-1]
    desktop[-1] = guard.Display("DISPLAY2", SECOND.area, True)
    with pytest.raises(guard.CapturePaused):
        guard.secondary()


def test_clear_time_resets_on_game_missing_monitor_or_probe_failure(desktop, monkeypatch):
    now = [0]
    monkeypatch.setattr(guard, "time", Record(monotonic=lambda: now[0]))

    def wait(seconds):
        now[0] += seconds
        assert now[0] <= 42
        desktop[:] = [PRIMARY] if now[0] == 16 else [PRIMARY, SECOND]

    def active(_):
        if now[0] == 24:
            raise OSError
        return now[0] <= 2 or now[0] == 10

    monkeypatch.setattr(guard, "_known_game", active)
    messages = []
    assert guard.wait_for_clear(Record(wait=wait), messages.append)
    assert now[0] == 36
    assert guard.NO_SCREEN in messages and guard.UNKNOWN in messages and guard.GAME in messages
    assert not guard.wait_for_clear(Record(wait=lambda _: True), messages.append)


@pytest.mark.parametrize("event", ["game", "disconnect", "primary_changed", "foreground"])
def test_interrupt_before_next_engine_step(desktop, monkeypatch, event):
    now = [0]
    monkeypatch.setattr(guard, "time", Record(monotonic=lambda:now[0]))
    own_pid = 41
    game_pids = {own_pid}
    monkeypatch.setattr(guard, "_known_game", lambda own: bool(game_pids - {own}))
    calls = []

    def step(n):
        calls.append(n)
        if event == "game":
            game_pids.add(42)
        elif event == "disconnect":
            desktop.pop()
        elif event == "primary_changed":
            desktop.reverse()
            desktop[0] = guard.Display("DISPLAY2", SECOND.area, True)
        else:
            monkeypatch.setattr(guard, "_window_state", Mock(side_effect=guard.CapturePaused(guard.GAME)))
        now[0] += .41

    controller = guard.WatchedController(Record(step=step), SECOND, own_pid)
    with pytest.raises(guard.CapturePaused):
        controller.step(2240)
    assert calls == [112]
    with pytest.raises(guard.CapturePaused):
        guard.WatchedController(Record(), SECOND, None)
