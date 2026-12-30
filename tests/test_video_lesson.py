from copy import deepcopy

from replay_clip_moments import lesson_moment
from test_master_intel_m0 import _clip_case, local_client


def records():
    src = {"digest_sha256": "b" * 64, "evidence_class": "observed_replay"}
    facts = {"source": src.copy(), "player": {"pid": 1},
             "resource_samples": [{"second": t, "evidence_class": "observed_replay"}
                                  for t in (0, 10, 20, 30, 40, 50)]}
    analysis = {
        "source": src, "players": [{"pid": 1}, {"pid": 2}],
        "replay": {"build": 98745, "duration_seconds": 257},
        "analysis_by_player": {"1": {"hard_data": {"fact_envelope": facts}}},
    }
    learning = {"selected_player_pid": "1", "one_priority_correction": {
        "status": "provisional", "code": "SUPPLY_BLOCK_EXPOSURE",
        "evidence_anchor": {"status": "calculated", "start_second": 40, "end_second": 80}}}
    return analysis, learning, facts


def test_short_window_uses_selected_tracker_anchor_even_without_team_clock():
    analysis, learning, facts = records()
    moment = lesson_moment(analysis, learning, "1")
    assert moment["event_start_loop"] == 40 * 16
    assert moment["loops_per_second"] == 22.4
    assert 0 <= moment["start_loop"] < 640 < moment["end_loop"] <= 257 * 22.4
    assert moment["end_loop"] - moment["start_loop"] <= 22.4 * 24
    assert not lesson_moment(analysis, learning, None)
    assert not lesson_moment(analysis, learning, "2")
    assert not lesson_moment(analysis, dict(learning, selected_player_pid="2"), "1")
    for key, change in [("player", {"pid": 2}), ("source", {"digest_sha256": "c"*64})]:
        mismatch = deepcopy(analysis)
        mismatch["analysis_by_player"]["1"]["hard_data"]["fact_envelope"][key].update(change)
        assert not lesson_moment(mismatch, learning, "1")
    analysis["source"]["evidence_class"] = "synthetic"
    assert not lesson_moment(analysis, learning, "1")


def test_inspection_without_a_correction_is_neutral_and_clock_is_bounded():
    analysis, _, facts = records()
    neutral = lesson_moment(analysis, {}, "1")
    assert neutral["label"] == "Opening review"
    assert neutral["event_start_loop"] in [row["second"] * 16 for row in facts["resource_samples"]]
    for seconds in (0, True, -10, 90000):
        analysis["replay"]["duration_seconds"] = seconds
        assert not lesson_moment(analysis, {}, "1")
    analysis["replay"].update(duration_seconds=257, tracker_duration_seconds=200)
    assert not lesson_moment(analysis, {}, "1")


def test_game_detection_uses_a_valid_prefix_and_fails_closed(monkeypatch):
    import master_intel as api
    from types import SimpleNamespace

    monkeypatch.setattr(api, "os", SimpleNamespace(name="nt", environ={"SystemRoot": "C:/Windows"}))
    result = SimpleNamespace(stdout=b'"SC2 Master Coach.exe","321"', returncode=0)

    def tasks(args, **options):
        assert args[2] == "IMAGENAME eq SC2*"
        return result

    monkeypatch.setattr(api.subprocess, "CREATE_NO_WINDOW", 0, raising=False)
    monkeypatch.setattr(api.subprocess, "run", tasks)
    assert not api._game_open()
    result.stdout = b'"SC2_x64.exe","532"'
    assert api._game_open()
    result.stdout = b""
    result.returncode = 1
    assert api._game_open()


def test_lesson_route_waits_for_game_and_reuses_only_its_own_window(local_client, tmp_path, monkeypatch):
    import master_intel as api

    url, _ = _clip_case(local_client, tmp_path)
    data = local_client.get(url).get_json()
    window = data["learning"]["lesson_moment"]
    endpoint = f"{url}/clips/{window['key']}"
    calls = []

    def capture(req, *, start_loop, end_loop, fps, loops_per_second):
        calls.append((req.player_id, start_loop, end_loop))
        loops = [start_loop]
        while loops[-1] < end_loop:
            loops.append(min(end_loop, start_loop + round(len(loops) * loops_per_second / fps)))
        for i in range(len(loops)):
            (req.output_dir / f"{i:06d}.jpg").write_bytes(b"test pair")
        return {"loops": loops, "player_id": req.player_id,
                "fps": fps, "loops_per_second": loops_per_second,
                "actual_game_render": True, "width": 1280, "height": 360}

    monkeypatch.setattr(api.renderer, "capture_replay_clip", capture)
    monkeypatch.setattr(api, "_game_open", lambda: True)
    assert local_client.post(endpoint, json={"player_pid": "1"}).status_code == 409
    body = {"player_pid": "2", "start_loop": 0, "end_loop": 900000}
    waiting = local_client.post(endpoint, json=body)
    assert waiting.status_code == 503 and waiting.get_json()["code"] == "game_open"
    assert not calls
    monkeypatch.setattr(api, "_game_open", lambda: False)
    first = local_client.post(endpoint, json=body)
    assert first.status_code == 200
    monkeypatch.setattr(api, "_game_open", lambda: True)
    assert local_client.post(endpoint, json=body).get_json() == first.get_json()
    assert calls == [(2, window["start_loop"], window["end_loop"])]


def test_lesson_rejects_endpoints_without_intervening_frames(local_client, tmp_path, monkeypatch):
    import master_intel as api

    url, _ = _clip_case(local_client, tmp_path)
    lesson = local_client.get(url).get_json()["learning"]["lesson_moment"]
    endpoint = f"{url}/clips/{lesson['key']}"

    def sparse(req, *, start_loop, end_loop, fps, loops_per_second):
        for index in (0, 1):
            (req.output_dir / f"{index:06d}.jpg").write_bytes(b"test pair")
        return {"loops": [start_loop, end_loop], "player_id": req.player_id,
                "fps": fps, "loops_per_second": loops_per_second,
                "actual_game_render": True, "width": 1280, "height": 360}

    monkeypatch.setattr(api.renderer, "capture_replay_clip", sparse)
    monkeypatch.setattr(api, "_game_open", lambda: False)
    assert local_client.post(endpoint, json={"player_pid": "2"}).status_code == 503
    assert local_client.post(endpoint, json={"player_pid": "2", "saved_only": True}).status_code == 409
