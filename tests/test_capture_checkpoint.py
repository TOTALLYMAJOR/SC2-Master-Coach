"""Durable replay progress through fresh contexts, without launching StarCraft."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from types import SimpleNamespace

import pytest

import match_video as mv
import sc2_frame_capture as engine
from capture_checkpoint import Partial
from test_sc2_frame_capture import clip_renderer


@pytest.fixture
def run(tmp_path, clip_renderer, monkeypatch):
    req, passes, moves, _ = clip_renderer
    root = tmp_path / "volume"
    root.mkdir()
    spec = {"key": "1" * 32, "duration_seconds": 1, "loops_per_second": 16, "fps": 8}
    seen = []
    monkeypatch.setattr(Partial, "interval", 2)

    def attempt(interrupt=None, *, pid="2", crash=False):
        store = Partial(tmp_path, root, spec, pid, lambda: None)
        with mv._staging(root, spec["key"], store) as (out, job):
            def progress(phase, count, total):
                seen.append((phase, count))
                if (phase, count) == interrupt:
                    if crash:
                        raise OSError("Closed between two saves")
                    raise mv.CapturePaused("Gameplay")

            result = engine.capture_full_match(replace(req, output_dir=out), duration_seconds=1, fps=8,
                                               loops_per_second=16, progress=progress, checkpoint=job)
            return result, (out / "views.mjpg").read_bytes()

    yield SimpleNamespace(attempt=attempt, seen=seen, passes=passes, moves=moves, root=root,
                          index=tmp_path / ("match-" + spec["key"] + ".progress.json"))
    mv._clear_paused()


def test_restart_after_player_and_observer_pauses_matches_continuous_render(run):
    for phase, count in [("player", 3), ("observer", 2), ("observer", 4)]:
        with pytest.raises(mv.CapturePaused):
            run.attempt((phase, count))
        mv._clear_paused()  # Drop every process-local file or status object.
        assert run.index.exists() and len(list(run.root.iterdir())) == 1
        assert json.loads(run.index.read_text())["state"][phase] == count
    result, actual = run.attempt()
    assert run.seen.count(("player", 3)) == 2
    assert run.seen.count(("observer", 2)) == run.seen.count(("observer", 4)) == 2
    assert len(run.moves) == 2 * len(result["loops"])
    assert not run.index.exists() and not list(run.root.iterdir())
    uninterrupted, expected = run.attempt()
    assert actual == expected
    assert result["loops"] == uninterrupted["loops"]
    assert all(sha256(actual[offset:offset+size]).hexdigest() == digest
               for offset, size, digest in result["frame_index"])


@pytest.mark.parametrize("phase", ["player", "observer"])
def test_abrupt_stop_only_resumes_through_last_confirmed_offset(run, phase):
    with pytest.raises(OSError, match="between"):
        run.attempt((phase, 3), crash=True)
    run.seen.clear()
    result, movie = run.attempt()
    assert run.seen[0] == (phase, 2)
    assert len(movie) == sum(row[1] for row in result["frame_index"])


@pytest.mark.parametrize("damage", ["player", "observer", "identity", "escape", "hardlink"])
def test_changed_or_redirected_data_cannot_be_published(run, damage):
    with pytest.raises(mv.CapturePaused):
        run.attempt(("observer", 2))
    mv._clear_paused()
    partial = next(run.root.iterdir())
    player = partial / "player.dat"
    movie = partial / "frames" / "views.mjpg"
    old = player.read_bytes()
    if damage == "escape":
        doc = json.loads(run.index.read_text())
        doc["token"] = "../elsewhere"
        run.index.write_text(json.dumps(doc))
    elif damage == "observer":
        movie.write_bytes(b"X" + movie.read_bytes()[1:])
    elif damage == "player":
        player.write_bytes(old[:-1] + bytes([old[-1] ^ 1]))
    elif damage == "hardlink":
        alias = run.root / "unrelated.dat"
        os.link(player, alias)
    with pytest.raises(mv.MatchUnavailable):
        run.attempt(pid="3" if damage == "identity" else "2")
    assert not run.index.exists()
    if damage == "hardlink":
        assert alias.read_bytes() == old


def test_changed_replay_and_camera_settings_are_rejected_before_continuation(run):
    with pytest.raises(mv.CapturePaused):
        run.attempt(("player", 2))
    mv._clear_paused()
    doc = json.loads(run.index.read_text())
    doc["state"]["identity"][0] = "a" * 64
    run.index.write_text(json.dumps(doc))
    with pytest.raises(mv.InvalidProgress, match="changed"):
        run.attempt()


@pytest.mark.parametrize("missing", [True, False])
def test_invalid_player_stream_can_be_retried_fresh(run, missing):
    with pytest.raises(mv.CapturePaused):
        run.attempt(("observer", 2))
    mv._clear_paused()
    position = json.loads(run.index.read_text())["state"]["cursor"]
    source = next(run.root.iterdir()) / "player.dat"
    if missing:
        source.unlink()
    else:
        with source.open("r+b") as f:
            f.seek(position)
            f.write(bytes(4))
    with pytest.raises(mv.InvalidProgress):
        run.attempt()
    assert not run.index.exists()
    _, movie = run.attempt()
    assert movie


def test_low_space_retains_checked_progress(run, tmp_path, monkeypatch):
    with pytest.raises(mv.CapturePaused):
        run.attempt(("observer", 2))
    mv._clear_paused()
    old = run.index.read_bytes()
    spec = json.loads(old)["binding"][1]
    monkeypatch.setattr(mv, "folder", lambda *args,**kwargs: run.root)
    monkeypatch.setattr(mv.shutil, "disk_usage", lambda _: SimpleNamespace(free=mv.RESERVE))
    with pytest.raises(mv.MatchUnavailable, match="too low"):
        mv.prepare(tmp_path,spec,"2",lambda *_:pytest.fail("unexpected render"))
    assert run.index.read_bytes() == old and next(run.root.iterdir()).is_dir()
    run.seen.clear()
    run.attempt()
    assert run.seen[0] == ("observer", 2)
