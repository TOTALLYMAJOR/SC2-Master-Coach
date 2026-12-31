from types import SimpleNamespace
from hashlib import sha256

import pytest

import master_intel as api
import match_video as mv
from test_master_intel_m0 import local_client, _clip_case


def test_explicit_both_views_and_missing_drive(local_client, tmp_path, monkeypatch):
    url, _ = _clip_case(local_client, tmp_path)
    data = local_client.get(url).get_json()
    spec = data["learning"]["full_match"]
    pid = data["selected_player_pid"]
    endpoint = url + "/matches/" + spec["key"]
    payload = {"player_pid": pid}
    disk = tmp_path / "D"
    disk.mkdir()
    monkeypatch.setattr(mv, "_drive", lambda: (disk, "first"))
    monkeypatch.setattr(api, "app_data_root", lambda: tmp_path)
    monkeypatch.setattr(api, "_game_open", lambda: True)
    monkeypatch.setattr(mv.shutil, "disk_usage", lambda _: SimpleNamespace(free=50 * 1024**3))
    assert local_client.post(endpoint, json={"player_pid":"999"}).status_code == 409
    assert local_client.post(url + "/matches/" + "0"*32, json=payload).status_code == 409
    assert not list(disk.iterdir())
    assert "Close StarCraft" in local_client.post(endpoint, json=payload).get_json()["error"]
    monkeypatch.setattr(api, "_game_open", lambda: False)
    calls = []

    def capture(req, *, duration_seconds, fps, loops_per_second, progress, checkpoint):
        assert req.output_dir.is_relative_to(disk)
        assert duration_seconds == 360 and fps == 8
        calls.append(req.player_id)
        last = round(loops_per_second * duration_seconds)
        loops = [6 + round(i * loops_per_second / fps) for i in range(2878)] + [last]
        (req.output_dir / "views.mjpg").write_bytes(b"pair" * len(loops))
        frames = [(i*4, 4, sha256(b"pair").hexdigest()) for i in range(len(loops))]
        progress("observer", len(loops), len(loops))
        return dict(loops=loops, frame_index=frames, first_camera_loop=5, head_trim_loops=6,
                    game_duration_loops=last, fps=fps, loops_per_second=loops_per_second,
                    player_id=req.player_id, width=1280, height=360,
                    actual_game_render=True, end_trimmed=False)

    temporary = []

    def interrupted(req, **kwargs):
        checkpoint = kwargs["checkpoint"]
        if not temporary:
            temporary.append(req.output_dir)
            checkpoint["player"] = 9
            raise mv.CapturePaused("Rendering paused for gameplay.")
        assert temporary == [req.output_dir]
        assert checkpoint["player"] == 9
        return capture(req, **kwargs)

    monkeypatch.setattr(api.renderer, "capture_full_match", interrupted)
    paused = local_client.post(endpoint, json=payload)
    assert paused.status_code == 503 and paused.get_json()["code"] == "render_paused"
    assert paused.get_json()["resumable"] and temporary[0].is_dir()
    assert not (mv.folder(tmp_path) / spec["key"]).exists()
    assert not list(tmp_path.glob("match-*.sha256"))
    monkeypatch.setattr(api, "_game_open", lambda: True)
    assert local_client.post(endpoint, json=payload).get_json()["resumable"]
    monkeypatch.setattr(api, "_game_open", lambda: False)
    result = local_client.post(endpoint, json=payload).get_json()
    assert result["ok"], result
    assert not mv.can_resume(spec["key"]) and not temporary[0].exists()
    base = result["base_url"]
    assert local_client.get(base + "002878.jpg").data == b"pair"
    assert local_client.get(base + "002879.jpg").status_code == 404
    assert local_client.get(base + "match.json").status_code == 404
    assert local_client.get(endpoint).get_json()["phase"] == "idle"
    monkeypatch.setattr(api, "_game_open", lambda: True)
    assert local_client.post(endpoint, json=payload).get_json()["ok"]
    assert calls == [int(pid)]
    monkeypatch.setattr(mv, "_drive", lambda: (disk, "another"))
    assert local_client.get(base + "000000.jpg").status_code == 404
    assert local_client.post(endpoint, json=payload).status_code == 409
    monkeypatch.setattr(mv, "_drive", lambda: (disk, "first"))
    target = mv.folder(tmp_path) / spec["key"]
    (target / "views.mjpg").write_bytes(b"replaced")
    assert local_client.get(base + "000000.jpg").status_code == 404
    (target / "match.json").write_bytes(b"{}")
    assert local_client.post(endpoint, json=payload).status_code == 409
    monkeypatch.setattr(api, "_case_player_selection", lambda _: {"selected_player_pid":"999"})
    assert local_client.get(base + "000001.jpg").status_code == 409


@pytest.mark.parametrize("stop", ["finish", "cancel", "player", "volume"])
def test_one_request_waits_repeatedly_and_rechecks_identity(local_client, tmp_path, monkeypatch, stop):
    url, _ = _clip_case(local_client, tmp_path)
    data = local_client.get(url).get_json()
    spec = data["learning"]["full_match"]
    endpoint = url + "/matches/" + spec["key"]
    payload = {"player_pid": data["selected_player_pid"], "auto_resume": True}
    disk = tmp_path / "D"
    disk.mkdir()
    windows = SimpleNamespace(**vars(api.os))
    windows.name = "nt"
    monkeypatch.setattr(api, "os", windows)
    monkeypatch.setattr(api, "app_data_root", lambda: tmp_path)
    monkeypatch.setattr(mv, "_drive", lambda: (disk, "original"))
    monkeypatch.setattr(mv.shutil, "disk_usage", lambda _: SimpleNamespace(free=50 * 1024**3))
    waits, passes = [], []
    monkeypatch.setattr(api, "_game_open", lambda: not waits)

    def wait(cancel, notify):
        with local_client.application.test_client() as other:
            state = other.get(endpoint).get_json()
            assert state["phase"] == "paused" and state["resumable"] == bool(passes)
            assert state["wait_id"] not in waits
            assert other.post(endpoint + "/cancel-wait", json={"wait_id": "old"}).status_code == 409
            waits.append(state["wait_id"])
            if stop == "cancel":
                assert other.post(endpoint + "/cancel-wait", json=state).status_code == 200
                assert cancel.is_set()
            if stop == "player":
                monkeypatch.setattr(api, "_case_player_selection", lambda _: {"selected_player_pid": "999"})
            if stop == "volume":
                monkeypatch.setattr(mv, "_drive", lambda: (disk, "different"))
        return not cancel.is_set()

    def render(req, *, checkpoint, duration_seconds, fps, loops_per_second, progress):
        passes.append(checkpoint.get("player", 0))
        if len(passes) < 3:
            checkpoint["player"] = len(passes) * 5
            raise mv.CapturePaused("Game detected")
        last = round(loops_per_second * duration_seconds)
        loops = [6 + round(i * loops_per_second / fps) for i in range(2878)] + [last]
        (req.output_dir / "views.mjpg").write_bytes(b"x" * len(loops))
        return dict(loops=loops, frame_index=[(i, 1, sha256(b"x").hexdigest()) for i in range(len(loops))],
                    first_camera_loop=5, head_trim_loops=6, game_duration_loops=last, fps=fps,
                    loops_per_second=loops_per_second, player_id=req.player_id, width=1280, height=360,
                    actual_game_render=True, end_trimmed=False)

    monkeypatch.setattr(api.play_guard, "wait_for_clear", wait)
    monkeypatch.setattr(api.renderer, "capture_full_match", render)
    response = local_client.post(endpoint, json=payload)
    if stop == "finish":
        assert response.status_code == 200 and len(waits) == 3
        assert passes == [0, 5, 10]
    else:
        assert response.status_code == 409 and not passes
        assert len(waits) == 1
    assert local_client.get(endpoint).get_json()["phase"] == "idle"
    assert not api._match_waits and not api._match_lock.locked()


def test_closing_discards_unfinished_frames(tmp_path):
    with pytest.raises(mv.CapturePaused):
        with mv._staging(tmp_path, "clip") as (out, job):
            job["player"] = 5
            stream = job["files"].enter_context((out / "views.mjpg").open("xb"))
            raise mv.CapturePaused
    assert not stream.closed and mv.can_resume("clip")
    mv._clear_paused()
    assert stream.closed and not out.exists() and not mv.can_resume("clip")


def test_reject_insufficient_space_and_incomplete_recording(tmp_path, monkeypatch):
    monkeypatch.setattr(mv.shutil, "disk_usage", lambda _: SimpleNamespace(free=mv.RESERVE))
    with pytest.raises(mv.MatchUnavailable, match="too low"):
        mv.check_space(tmp_path, 1)
    with pytest.raises(mv.MatchUnavailable, match="did not cover"):
        mv.validate({"loops":[6,8], "game_duration_loops":22, "fps":8, "player_id":1,
                     "width":1280,"height":360,"actual_game_render":True, "end_trimmed":False,
                     "first_camera_loop":5, "head_trim_loops":6, "loops_per_second":22.4},
                    {"loops_per_second":22.4,"duration_seconds":1}, "1")
