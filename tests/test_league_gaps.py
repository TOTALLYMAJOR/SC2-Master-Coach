import unittest
from league_gaps import first_gap, context


class TestGaps(unittest.TestCase):
    def setUp(self):
        self.stats = [dict(second=i*10, food_used=20, food_made=23, workers=18, minerals=100)
                      for i in range(1, 7)]
        self.group = dict(players=10, scope="build", trend=[[160*i,23,20] for i in range(1,7)])
        self.ref = dict(clocks={m: {"Gold": self.group if m=="5" else {}} for m in ("5","10","15")})

    def detect(self, limit=960):
        return first_gap(self.stats,self.ref,"Gold",limit)

    def test_sustained(self):
        self.assertEqual(self.detect()["loop"],160)
        self.assertEqual(self.detect()["through"],640)
        self.assertNotIn("loop", self.detect(639))

    def test_one_metric_and_no_spike(self):
        self.stats[2].update(food_used=21,workers=19)
        self.assertNotIn("loop",self.detect())
        self.stats[2]["workers"]=18
        self.assertEqual(self.detect()["metric"],"workers")

    def test_sample_and_clock(self):
        self.group["players"]=9
        self.assertEqual(self.detect()["through"],0)
        self.group["players"]=10
        self.stats.append(self.stats[2])
        self.assertEqual(self.detect()["through"],320)
        self.stats.pop()
        self.stats.pop(2)
        self.assertEqual(self.detect()["through"],320)

    def test_time_scoped_context(self):
        own=dict(stats=self.stats,combat_events=[dict(second=60,kind="died",category="worker")])
        self.assertNotIn("worker deaths",context(own,self.detect(),"Terran")["observed"])

def test_observer_gap_camera_and_clock(monkeypatch, tmp_path):
    from contextlib import nullcontext
    from types import SimpleNamespace
    import sc2_frame_capture as capture

    class Controller:
        loop = 0

        def observe(self):
            return SimpleNamespace(observation=SimpleNamespace(game_loop=self.loop))

        def step(self, count):
            self.loop += count

        def observer_act(self, action):
            assert action == (5, 10)

    controller = Controller()
    req = capture.CaptureRequest(tmp_path / "sample.SC2Replay", tmp_path, 0, 6, width=640, height=360)

    def unexpected_restart():
        raise AssertionError("An observer-only gap clip must use just one pass")

    def start(request, *, clip, observer):
        assert clip and observer and request.player_id == 6
        return nullcontext(capture._ReplaySession(
            controller=controller, info=SimpleNamespace(game_duration_loops=6000),
            replay_data=b"", replay_version=None, version_resolution={},
            runtime_context=None, map_data_error=None, restart_as_observer=unexpected_restart,
        ))

    def image(request, control, target, observer, enemies, units):
        assert control.loop == target and observer
        return SimpleNamespace(save=lambda *a, **kw: None)
    monkeypatch.setattr(capture, "_replay_controller", start)
    monkeypatch.setattr(capture, "_camera_track", lambda data, pid: [(1,5,10)])
    monkeypatch.setattr(capture, "_camera_action", lambda x,y: (x,y))
    monkeypatch.setattr(capture, "_clip_image", image)
    result = capture.capture_gap_clip(req,start_loop=3824,end_loop=4976,loops_per_second=22.4)
    assert result["observer_only"] and result["player_id"] == 6
    assert result["loops"][::60][:2] == [3824,4160]
    assert result["loops"][-1] == 4976
