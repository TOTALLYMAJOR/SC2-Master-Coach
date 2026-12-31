"""Exercise both capture passes with a deterministic SC2 controller double."""

from contextlib import contextmanager
from types import SimpleNamespace as Record

from PIL import Image
import pytest

import sc2_frame_capture as capture


@pytest.fixture
def replay(tmp_path, monkeypatch):
    request = capture.CaptureRequest(tmp_path / "fixture.SC2Replay", tmp_path / "frames",
                                     0, 2, width=64, height=36)
    state = Record(request=request, end=25, loop=0, observer=False, calls=[], phases=[],
                   track=[(5, 1.0, 2.0), (12, 3.0, 4.0)], early_end=False)

    def step(count):
        state.loop += count

    def observe(disable_fog=False):
        if not state.loop:
            return Record(observation=Record(game_loop=0))
        assert disable_fog is state.observer
        state.calls.append((state.observer, state.loop, state.camera))
        # Distinct solid BGR views and one visible enemy. Larger than a JS
        # safe integer to catch any lossy handling of internal SC2 unit tags.
        color = b"\xff\x00\x00" if state.observer else b"\x00\x00\xff"
        plane = Record(size=Record(x=64, y=36), bits_per_pixel=24, data=color * (64 * 36))
        visible = Record(owner=3, tag=2**61 + 1, pos=Record(x=1, y=2), unit_type=4, display_type=1)
        loop = state.loop
        if state.early_end and state.observer and loop == state.end:
            loop -= 1
        return Record(player_result=loop == getattr(state, "winner", None),
                      observation=Record(game_loop=loop, raw_data=Record(units=[visible]),
                      render_data=Record(map=plane, HasField=lambda key: key == "map")))

    def restart():
        assert state.loop == getattr(state, "restart_at", state.end) and not state.observer
        state.loop, state.observer = 0, True

    @contextmanager
    def session(req, *, clip, observer):
        assert req == request and clip and not observer
        controller = Record(observe=observe, step=step,
                            observer_act=lambda xy: setattr(state, "camera", xy))
        yield Record(controller=controller, info=Record(game_duration_loops=state.end),
                     replay_data=b"fixture", restart_as_observer=restart)

    def track(data, pid, enemies, losses=None):
        assert data == b"fixture" and pid == 2
        enemies.add(3)
        return state.track

    def cue(player, observer, x, y, visible, units, previous, focus):
        assert set(visible) == set(units) == {2**61 + 1}
        assert player.getpixel((0, 0)) == (255, 0, 0)
        assert observer.getpixel((0, 0)) == (0, 0, 255)
        return None, {"hidden": False, "moving": False, "unit": "fixture"}

    monkeypatch.setattr(capture, "_replay_controller", session)
    monkeypatch.setattr(capture, "_camera_track", track)
    monkeypatch.setattr(capture, "_camera_action", lambda x, y: (x, y))
    monkeypatch.setattr(capture, "_frame_cue", cue)
    return state


def _full(replay, **overrides):
    args = dict(duration_seconds=1, fps=8, loops_per_second=22.4,
                progress=lambda *event: replay.phases.append(event))
    return capture.capture_full_match(replay.request, **{**args, **overrides})


@pytest.mark.parametrize("fps,expected", [(4, [6, 12, 17, 23, 25]),
                                          (8, [6, 9, 12, 14, 17, 20, 23, 25])])
def test_pair_both_views_at_exact_loops_with_progress_and_cleanup(replay, fps, expected):
    output = replay.request.output_dir

    def progress(phase, completed, total):
        replay.phases.append((phase, completed, total))
        assert not list(output.glob("*.png"))

    result = _full(replay, fps=fps, progress=progress)
    assert result["loops"] == expected
    assert result["first_camera_loop"] == 5
    assert result["head_trim_loops"] == 6 and result["start_trimmed"]
    assert result["game_duration_loops"] == 25 and not result["end_trimmed"]
    assert result["warnings"] == [] and set(result["cues"]) == set(map(str, expected))
    assert (result["width"], result["height"], result["player_id"]) == (128, 36, 2)
    assert replay.calls == [(observer, t, (1, 2) if t <= 12 else (3, 4))
                            for observer in (False, True) for t in expected]
    n = len(expected)
    assert replay.phases == [(phase, i, n) for phase in ("player", "observer") for i in range(n + 1)]
    assert sorted(p.name for p in output.iterdir()) == ["views.mjpg"]
    from io import BytesIO
    from match_video import frame
    assert len(result["frame_index"]) == n
    with Image.open(BytesIO(frame(output, n-1, result["frame_index"]))) as image:
        assert image.getpixel((16, 16))[0] > 240
        assert image.getpixel((96, 16))[2] > 240
        assert "visible_tags" not in image.info


def test_short_clip_still_uses_requested_window(replay):
    replay.end = 20
    result = capture.capture_replay_clip(replay.request, start_loop=9, end_loop=20)
    assert result["loops"] == [9, 12, 15, 17, 20]
    assert not result["start_trimmed"] and not result["end_trimmed"]
    assert result["cues"]["9"]["unit"] == "fixture"


@pytest.mark.parametrize("settings", [{"fps": 6}, {"fps": 4.0}, {"duration_seconds": 3601},
                                      {"duration_seconds": True}, {"loops_per_second": float("nan")},
                                      {"loops_per_second": 1}, {"progress": None}])
def test_invalid_settings_rejected_before_start(replay, settings):
    with pytest.raises(capture.CaptureUnavailable):
        _full(replay, **settings)
    assert not replay.request.output_dir.exists()


@pytest.mark.parametrize("end", [0, 6, 80641])
def test_unusable_actual_length_rejected_even_with_short_duration_hint(replay, end):
    replay.end = end
    with pytest.raises(capture.CaptureUnavailable):
        _full(replay)
    assert not replay.phases


def test_missing_last_observer_frame_never_claims_completion(replay):
    replay.early_end = True
    with pytest.raises(capture.CaptureUnavailable, match="same requested game loop"):
        _full(replay)
    phase, count, total = replay.phases[-1]
    assert phase == "observer" and count == total - 1
    assert not list(replay.request.output_dir.rglob("*.png"))


def test_confirmed_winner_before_archive_end(replay):
    replay.winner = replay.restart_at = 20
    result = _full(replay)
    assert result["loops"][-1] == result["result_loop"] == 20
    assert result["game_duration_loops"] == 25
    assert len(result["frame_index"]) == 6


@pytest.mark.parametrize("during", ["player", "observer"])
def test_resume_keeps_frames_across_engine_shutdown(replay, during):
    from contextlib import ExitStack
    from play_guard import CapturePaused

    def interrupt(phase, n, total):
        if phase == during and n == 3:
            raise CapturePaused("Game started")

    with ExitStack() as files:
        checkpoint = {"files": files}
        with pytest.raises(CapturePaused):
            _full(replay, checkpoint=checkpoint, progress=interrupt)
        replay.loop, replay.observer = 0, False
        if during == "observer":
            replay.restart_at = 0
        result = _full(replay, checkpoint=checkpoint)
        assert len(result["frame_index"]) == 8
        assert [(observer, t) for observer, t, _ in replay.calls] == [
            (side, loop) for side in (False, True) for loop in result["loops"]]


def test_progress_can_abort_capture_and_clean_its_staging(replay):
    def cancel(phase, completed, total):
        if completed == 2:
            raise OSError("insufficient space")

    with pytest.raises(OSError, match="insufficient space"):
        _full(replay, progress=cancel)
    # The caller owns the uncommitted movie. No lossless staging data remains.
    assert [p.name for p in replay.request.output_dir.iterdir()] == ["views.mjpg"]
    assert not (replay.request.output_dir / "views.mjpg").stat().st_size
