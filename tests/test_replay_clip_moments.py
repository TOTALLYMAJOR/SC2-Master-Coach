from replay_clip_moments import clip_moments
from test_master_intel_m0 import _fight, _selected_team_url, local_client


def _case(client, tmp_path):
    streams = {1: [], 2: [_fight(t, 2, 4) for t in (4, 6, 100, 115, 500, 504)],
               3: [], 4: [], 5: [_fight(110, 5, 1)], 6: []}
    url = _selected_team_url(client, tmp_path, "moments", 20,
                             configure=lambda a: a["replay"].update(
                                 tracker_duration_seconds=504, duration_seconds=360, build=90000),
                             combat_streams=streams)
    data = client.get(url).get_json()
    return data["analysis"], data["learning"]


def test_moments_use_tracker_clock_and_merge_coincident_cues(local_client, tmp_path):
    analysis, learning = _case(local_client, tmp_path)
    first, middle, opening, last = clip_moments(analysis, learning, "2")
    assert first["start_loop"] == 0
    assert "Possible isolation" in first["label"] and "Personal losses" in first["label"]
    assert "Attack timing" in middle["label"]
    assert middle["event_start_loop"] == 1600 and middle["event_end_loop"] == 1840
    assert middle["start_loop"] == 1264 and middle["end_loop"] == 2176
    assert opening["label"] == "Worker count plateau"
    assert opening["event_end_loop"] == 300 * 16
    assert last["end_loop"] == 504 * 16


def test_moments_reject_untrusted_ownership_and_clock(local_client, tmp_path):
    analysis, learning = _case(local_client, tmp_path)
    for pid in (None, "3", True, "0"):
        assert not clip_moments(analysis, learning, pid)
    replay = analysis["replay"]
    for tracker in (None, False, 0, 360, 10000):
        replay["tracker_duration_seconds"] = tracker
        assert not clip_moments(analysis, learning, "2")
    replay["tracker_duration_seconds"] = 504
    analysis["source"]["evidence_class"] = "synthetic"
    assert not clip_moments(analysis, learning, "2")
