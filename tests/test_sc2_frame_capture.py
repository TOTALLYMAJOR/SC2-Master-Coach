from pathlib import Path
from contextlib import nullcontext
from types import SimpleNamespace
import pytest

import app as app_module
import sc2_frame_capture as renderer
from sc2_frame_capture import MAX_CAPTURE_GAME_LOOP, _safe_name


def _decision_scene():
    # Eight observations per second, starting ten seconds before the loss.
    samples = [(loop, 45, 50) for loop in range(160, 354, 2)]
    sightings = {loop: {7: (40 + (loop - 160) / 16, 50, 5, 48)} for loop, _, _ in samples}
    return samples, sightings, [(320, 50, 50, 5)]


def test_decision_windows_use_latest_visible_sample_with_required_lead():
    samples, sightings, losses = _decision_scene()
    windows = renderer._decision_windows(samples, sightings, losses, 16)
    assert sorted((w["loop"], w["action"], w["loss_loop"]) for w in windows) == [
        (224, "Scout", 320),
        (272, "Reposition", 320),
        (304, "Retreat", 320),
    ]


@pytest.mark.parametrize("issue", ["unseen", "remote", "wrong_owner", "post_loss"])
def test_decision_windows_require_relevant_pre_loss_sightings(issue):
    samples, sightings, losses = _decision_scene()
    if issue == "unseen":
        sightings = {loop: {} for loop in sightings}
    elif issue == "remote":
        losses = [(320, 90, 50, 5)]
    elif issue == "wrong_owner":
        losses = [(320, 50, 50, 6)]
    else:
        sightings = {loop: enemies if loop > 320 else {} for loop, enemies in sightings.items()}
    assert renderer._decision_windows(samples, sightings, losses, 16) == []


def test_clip_cue_requires_enemy_evidence_and_tracks_world_motion():
    from PIL import Image

    player = Image.new("RGB", (640, 360))
    observer = player.copy()
    enemy = {7: (10, 20, 5, 494)}
    previous = {7: (9.7, 20, 5, 494)}
    assert renderer._frame_cue(player, observer, 10, 20, set(), enemy, previous) == (None, None)
    observer.paste("white", (305, 170, 335, 190))
    assert renderer._frame_cue(player, observer, 10, 20, set(), {}, previous) == (None, None)
    assert renderer._frame_cue(player, observer, 40, 20, set(), enemy, previous) == (None, None)
    tag, cue = renderer._frame_cue(player, observer, 10, 20, set(), enemy, previous)
    assert tag == 7 and cue == dict(hidden=True, moving=True, x=.5, y=.5, unit="SwarmHost")
    _, cue = renderer._frame_cue(player, observer, 11, 20, {7}, enemy, enemy)
    assert not cue["hidden"] and not cue["moving"] and cue["x"] < .5


def test_still_decodes_bgr_channels(tmp_path):
    from PIL import Image

    plane = SimpleNamespace(size=SimpleNamespace(x=1, y=1), bits_per_pixel=24, data=bytes([7, 53, 200]))
    path = tmp_path / "still.png"
    renderer._save_rgb_image(plane, path)
    with Image.open(path) as image:
        assert image.getpixel((0, 0)) == (200, 53, 7)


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
    monkeypatch.setattr(renderer.play_guard, "launch_options", lambda size: (None, {}))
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
    args["output_dir"].mkdir()
    for suffix in ("-player-pov.png", "-observer-truth.png", ".json"):
        (args["output_dir"] / f"moment-000020-p1-g32{suffix}").write_bytes(b"{}")

    legacy = renderer.capture_replay_views(renderer.CaptureRequest(**args))
    exact = renderer.capture_replay_views(renderer.CaptureRequest(**args, game_loop=32))
    cached = renderer.capture_replay_views(renderer.CaptureRequest(**args, game_loop=32))

    assert legacy["target_game_loop"] == legacy["reached_game_loop"] == 45
    assert exact["target_game_loop"] == exact["reached_game_loop"] == 32
    assert legacy["frames"]["player"]["filename"] != exact["frames"]["player"]["filename"]
    assert "-bgr1-" in exact["frames"]["player"]["filename"]
    assert cached == exact
    assert len(start_calls) == 2


def test_clip_camera_uses_resolved_player_instead_of_user_slot(monkeypatch):
    import sc2reader

    def event(pid, user, loop, x):
        return SimpleNamespace(player=SimpleNamespace(pid=pid), pid=user, frame=loop,
                               name="CameraEvent", x=x, y=x)

    replay = SimpleNamespace(game_events=[
        event(3, 2, 3, 12), event(2, 1, 7, 20), event(2, 1, 9, 0), event(2, 1, 12, 24),
    ])
    monkeypatch.setattr(sc2reader, "load_replay", lambda *_a, **_k: replay)
    assert renderer._camera_track(b"replay", 2) == [(7, 20, 20), (12, 24, 24)]
    with pytest.raises(renderer.CaptureUnavailable):
        renderer._camera_track(b"replay", 1)


@pytest.fixture
def clip_renderer(monkeypatch, tmp_path):
    monkeypatch.setattr(renderer.play_guard, "launch_options", lambda size: (None, {}))
    from pysc2 import run_configs
    from s2clientprotocol import sc2api_pb2 as sc_pb

    passes, moves = [], []
    fault = SimpleNamespace(drift=None, launches=0, change_replay=False, reset=True)

    class Controller:
        loop = 0

        def __init__(self):
            fault.launches += 1

        def replay_info(self, data):
            return SimpleNamespace(local_map_path=None, game_duration_loops=17)

        def start_replay(self, request):
            if fault.reset:
                self.loop = 0
            self.observer = request.observed_player_id == 0
            assert request.observed_player_id in (0, 2)
            assert request.disable_fog == self.observer
            assert not request.realtime
            if not self.observer:
                assert request.options.raw and not request.options.show_cloaked
            assert request.options.render.resolution.x == 16
            assert request.options.render.resolution.y == 16
            passes.append(request.observed_player_id)

        def step(self, amount):
            self.loop += amount

        def observer_act(self, action):
            point = action.camera_move.world_pos
            moves.append((self.observer, point.x, point.y))

        def observe(self, disable_fog=False):
            assert self.observer or not disable_fog
            response = sc_pb.ResponseObservation()
            obs = response.observation
            obs.game_loop = self.loop + int(self.loop == 13 and fault.drift == self.observer)
            obs.player_common.player_id = 0 if self.observer else 2
            # Native camera telemetry can lag the recorded center.
            if not self.observer:
                camera = obs.raw_data.player.camera
                camera.x = 40 + self.loop
                camera.y = 80 - self.loop
            image = obs.render_data.map
            image.size.x = image.size.y = 16
            image.bits_per_pixel = 24
            image.data = bytes([0, 0, 255] if self.observer else [255, 0, 0]) * 16 * 16
            return response

    def replay_data(path):
        return b"changed" if passes and fault.change_replay else b"test"

    config = SimpleNamespace(start=lambda **kwargs: nullcontext(Controller()), replay_data=replay_data)
    monkeypatch.setattr(renderer, "_camera_track",
                        lambda *_: [(6, 13., 12.), (10, 20., 22.), (13, 31., 27.)])
    monkeypatch.setattr(run_configs, "get", lambda: config)
    monkeypatch.setattr(renderer, "_select_replay_run_config", lambda data: (config, None, {}))
    monkeypatch.setattr(renderer, "_configure_windows_runtime", lambda config: {})
    req = renderer.CaptureRequest(tmp_path / "test", tmp_path, 0, 2, width=16, height=16)
    req.replay_path.touch()
    return req, passes, moves, fault


def test_clip_streams_independent_replays_at_matching_camera_and_loops(clip_renderer):
    from PIL import Image

    req, passes, moves, fault = clip_renderer
    clip = renderer.capture_replay_clip(req, start_loop=1, end_loop=23)
    assert passes == [2, 0]
    assert fault.launches == 1
    assert clip["start_trimmed"] and clip["end_trimmed"]
    assert clip["loops"] == [7, 10, 13, 15, 17]
    # Events at the exact target loop must first affect the next sample.
    centers = [(13, 12), (13, 12), (20, 22), (31, 27), (31, 27)]
    assert moves == [(observer, x, y) for observer in (False, True) for x, y in centers]
    with Image.open(req.output_dir / "000004.jpg") as frame:
        assert frame.size == (32, 16)
        assert frame.getpixel((4, 4))[0] < 5
        assert frame.getpixel((4, 4))[2] > 250
        assert frame.getpixel((28, 4))[0] > 250
        assert frame.getpixel((28, 4))[2] < 5


def test_clip_rejects_replaced_source_between_passes(clip_renderer):
    req, passes, _, fault = clip_renderer
    fault.change_replay = True
    with pytest.raises(renderer.CaptureUnavailable, match="changed"):
        renderer.capture_replay_clip(req, start_loop=7, end_loop=17)
    assert passes == [2]
    assert not list(req.output_dir.glob("*.jpg"))


def test_clip_rejects_a_second_pass_without_a_rewind(clip_renderer):
    req, _, _, fault = clip_renderer
    fault.reset = False
    with pytest.raises(renderer.CaptureUnavailable, match="advanced"):
        renderer.capture_replay_clip(req, start_loop=7, end_loop=17)
    assert not list(req.output_dir.glob("*.jpg"))


@pytest.mark.parametrize("observer", [False, True])
def test_clip_rejects_drift_in_either_pass(clip_renderer, observer):
    req, _, _, fault = clip_renderer
    fault.drift = observer
    with pytest.raises(renderer.CaptureUnavailable, match="loop"):
        renderer.capture_replay_clip(req, start_loop=7, end_loop=17)


def test_clip_rejects_interval_before_recorded_camera(clip_renderer):
    req, _, moves, _ = clip_renderer
    with pytest.raises(renderer.CaptureUnavailable, match="camera"):
        renderer.capture_replay_clip(req, start_loop=1, end_loop=6)
    assert not moves
