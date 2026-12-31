"""Coach Lens activity is scoped to the selected player and the replay clock."""

from hashlib import sha256
from types import SimpleNamespace as Record
from io import BytesIO
import bz2

import mpyq
import pytest

import replay_activity as module


DATA = b"local replay"
DIGEST = sha256(DATA).hexdigest()


def action(player, loop, name="SelectionEvent"):
    return Record(name=name, pid=player.uid, player=player, frame=loop, second=loop // 16)


@pytest.fixture
def case(monkeypatch):
    player = Record(pid=2, uid=1, play_race="Protoss", is_human=True, is_observer=False)
    other = Record(pid=1, uid=0, play_race="Protoss", is_human=True, is_observer=False)
    setup = [Record(name="PlayerSetupEvent", pid=p.pid, uid=p.uid, frame=0) for p in (player, other)]
    game = [
        action(other, 1), action(player, 13), action(player, 22, "BasicCommandEvent"),
        action(player, 22, "SetControlGroupEvent"), action(player, 23, "CameraEvent"),
        action(player, 36, "CommandManagerStateEvent"), action(player, 55, "UpdateTargetPointCommandEvent"),
        action(player, 64, "UpdateTargetUnitCommandEvent"), action(other, 90, "DataCommandEvent"),
        action(player, 640, "TargetPointCommandEvent"), action(player, 664, "PlayerLeaveEvent"),
    ]
    replay = Record(build=98745, frames=672, game_length=Record(seconds=30), players=[player, other],
                    plugin_failures=[], tracker_events=setup, game_events=game)
    monkeypatch.setattr(module, "_parse", lambda data: replay)
    analysis = {"players": [{"pid": p.pid, "race": p.play_race} for p in replay.players],
                "source": {"evidence_class": "observed_replay", "digest_sha256": DIGEST},
                "replay": {"build": 98745, "duration_seconds": 30, "tracker_duration_seconds": 42},
                "analysis_by_player": {"1": {}, "2": {}}}
    return replay, analysis, {"start_loop": 416, "end_loop": 672, "loops_per_second": 22.4}


def test_selected_player_uses_resolved_actor_and_tracker_not_raw_client_id(case):
    _, analysis, moment = case
    assert module.replay_activity(DATA, analysis, "2", moment) == {
        "player_id": "2", "digest_sha256": DIGEST, "loops_per_second": 22.4,
        "end_loop": 664, "action_loops": [13, 22, 22, 640],
    }
    switched = module.replay_activity(DATA, analysis, "1", moment)
    assert switched["action_loops"] == [1, 90]
    assert switched["end_loop"] == 672


@pytest.mark.parametrize("pid", [None, "", "02", "3", True, 2])
def test_omit_missing_selection_or_unsupported_source_before_parse(case, monkeypatch, pid):
    _, analysis, moment = case
    monkeypatch.setattr(module, "_parse", lambda _: pytest.fail("unnecessary parse"))
    assert module.replay_activity(DATA, analysis, pid, moment) is None
    assert module.replay_activity(DATA, analysis, "2", None) is None
    assert module.replay_activity(b"changed", analysis, "2", moment) is None
    analysis["source"]["evidence_class"] = "synthetic"
    assert module.replay_activity(DATA, analysis, "2", moment) is None


@pytest.mark.parametrize("change", [
    lambda r: r.tracker_events.clear(),
    lambda r: r.tracker_events.append(r.tracker_events[0]),
    lambda r: setattr(r.tracker_events[0], "uid", 0),
    lambda r: setattr(r.players[0], "is_observer", True),
    lambda r: setattr(r.players[0], "play_race", "Zerg"),
    lambda r: setattr(r.game_events[1], "player", r.players[1]),
    lambda r: setattr(r.game_events[1], "pid", 2),
    lambda r: setattr(r.game_events[1], "second", 1),
    lambda r: setattr(r.game_events[1], "frame", True),
    lambda r: setattr(r.game_events[2], "frame", 5),
    lambda r: setattr(r.game_events[-1], "frame", 673),
    lambda r: r.game_events.append(action(r.players[0], 665)),
    lambda r: r.game_events.append(action(r.players[1], 665, "HijackReplayGameEvent")),
    lambda r: r.game_events.clear(),
    lambda r: r.plugin_failures.append("ContextLoader"),
])
def test_uncertain_attribution_or_inconsistent_tracker_clock_withholds_trace(case, change):
    replay, analysis, moment = case
    change(replay)
    assert module.replay_activity(DATA, analysis, "2", moment) is None


def test_build_and_both_clocks_must_match(case):
    replay, analysis, moment = case
    for field in ("build", "duration_seconds", "tracker_duration_seconds"):
        analysis["replay"][field] += 1
        assert module.replay_activity(DATA, analysis, "2", moment) is None
        analysis["replay"][field] -= 1
    moment["loops_per_second"] = 16
    assert module.replay_activity(DATA, analysis, "2", moment) is None
    replay.build = analysis["replay"]["build"] = 34783
    replay.game_length.seconds = analysis["replay"]["duration_seconds"] = 42
    assert module.replay_activity(DATA, analysis, "2", moment)["action_loops"][-1] == 640


def test_optional_reader_failure_or_over_limit_cannot_report_zero(case, monkeypatch):
    _, analysis, moment = case
    monkeypatch.setattr(module, "_MAX_ACTIONS", 3)
    assert module.replay_activity(DATA, analysis, "2", moment) is None

    def unsupported(_):
        raise RuntimeError("unsupported stream")

    monkeypatch.setattr(module, "_parse", unsupported)
    assert module.replay_activity(DATA, analysis, "2", moment) is None


def test_member_checks_size_even_if_header_underreports_decompressed_length():
    raw = b"x" * 70_000
    blob = b"\x10" + bz2.compress(raw)
    block = Record(offset=0, archived_size=len(blob), size=len(raw),
                   flags=mpyq.MPQ_FILE_EXISTS | mpyq.MPQ_FILE_SINGLE_UNIT | mpyq.MPQ_FILE_COMPRESS)
    archive = Record(file=BytesIO(blob), header={"offset": 0}, block_table=[block],
                     get_hash_table_entry=lambda _: Record(block_table_index=0))
    assert module.read_replay_member(archive, "replay.game.events", len(raw)) == raw
    with pytest.raises(ValueError):
        module.read_replay_member(archive, "replay.game.events", len(raw) - 1)
    block.size -= 1
    with pytest.raises(ValueError):
        module.read_replay_member(archive, "replay.game.events", len(raw))
