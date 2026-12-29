"""No SC2 process or visible window is started by these checks."""
from types import SimpleNamespace as Record
from unittest.mock import Mock

import pytest

import desktop_app
import play_guard as guard

PRIMARY = guard.Display("DISPLAY1", (0, 0, 1920, 1032), True)
SECOND = guard.Display("DISPLAY2", (1920, 0, 3840, 1032), False)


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
