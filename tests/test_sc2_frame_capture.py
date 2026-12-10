from pathlib import Path
from contextlib import nullcontext
from types import SimpleNamespace

import app as app_module
import sc2_frame_capture as renderer
from sc2_frame_capture import MAX_CAPTURE_GAME_LOOP, _safe_name


def test_capture_filename_is_safe():
    assert _safe_name("7:13 / Bad fight?!") == "7-13-Bad-fight"


def test_capture_api_accepts_optional_game_loop_and_rejects_invalid_values(
    monkeypatch, tmp_path: Path
):
    requests = []

    def capture(req):
        requests.append(req)
        return {}

    monkeypatch.setattr(app_module, "resolve_case_replay", lambda _: tmp_path / "case.SC2Replay")
    monkeypatch.setattr(app_module, "resolve_case_frames", lambda _: tmp_path / "frames")
    monkeypatch.setattr(app_module, "capture_replay_views", capture)
    client = app_module.app.test_client()
    base = {"case_id": "case", "player_id": 2, "second": 40}
    url = "/api/replay/capture"

    assert client.post(url, json=base).status_code == 200
    for game_loop in (0, 640, MAX_CAPTURE_GAME_LOOP):
        assert client.post(url, json={**base, "game_loop": game_loop}).status_code == 200
    for invalid in (True, -1, 640.1, "640", MAX_CAPTURE_GAME_LOOP + 1):
        assert client.post(url, json={**base, "game_loop": invalid}).status_code == 400
    assert [req.game_loop for req in requests] == [None, 0, 640, MAX_CAPTURE_GAME_LOOP]
    assert all(req.second == 40 for req in requests)


def test_capture_renderer_uses_explicit_loop_and_separate_cache(monkeypatch, tmp_path):
    from pysc2 import run_configs

    class Controller:
        game_loop = 0

        def replay_info(self, _data):
            return SimpleNamespace(local_map_path=None, game_duration_seconds=10, game_duration_loops=224)

        def start_replay(self, _request):
            self.game_loop = 0

        def step(self, count):
            self.game_loop += count

        def observe(self, **_kwargs):
            render = SimpleNamespace(map=object(), HasField=lambda field: field == "map")
            return SimpleNamespace(
                observation=SimpleNamespace(game_loop=self.game_loop, render_data=render),
                player_result=[],
            )

    controller = Controller()
    start_calls = []

    def start(**_kwargs):
        start_calls.append(True)
        return nullcontext(controller)

    def save_image(_image, path):
        path.touch()
        return {"filename": path.name}

    config = SimpleNamespace(start=start, replay_data=lambda _path: b"test replay")
    monkeypatch.setattr(run_configs, "get", lambda: config)
    monkeypatch.setattr(renderer, "_select_replay_run_config", lambda _data: (config, None, {}))
    monkeypatch.setattr(renderer, "_configure_windows_runtime", lambda _config: {})
    monkeypatch.setattr(renderer, "_save_rgb_image", save_image)
    replay_path = tmp_path / "case.SC2Replay"
    replay_path.touch()
    args = dict(replay_path=replay_path, output_dir=tmp_path / "frames", second=2, player_id=1)

    legacy = renderer.capture_replay_views(renderer.CaptureRequest(**args))
    exact = renderer.capture_replay_views(renderer.CaptureRequest(**args, game_loop=32))
    cached = renderer.capture_replay_views(renderer.CaptureRequest(**args, game_loop=32))

    assert legacy["target_game_loop"] == legacy["reached_game_loop"] == 45
    assert exact["target_game_loop"] == exact["reached_game_loop"] == 32
    assert legacy["frames"]["player"]["filename"] != exact["frames"]["player"]["filename"]
    assert cached == exact
    assert len(start_calls) == 2
