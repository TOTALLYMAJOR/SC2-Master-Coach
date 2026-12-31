from types import SimpleNamespace as NS

import pytest

from scripts.calibrate_battle import SyncError, advance, choose, evaluate, score


def test_advance_recovers_short_steps_from_observed_offset():
    steps = []
    observations = iter([109, 112, 117])

    def step(count):
        steps.append(count)
        return NS(simulation_loop=117)  # The step reply alone cannot verify a frame.

    def observe(*, disable_fog):
        assert not disable_fog
        return NS(observation=NS(game_loop=next(observations)), player_result=[])

    result = advance(NS(step=step, observe=observe), 105, 117, chunk=8)
    assert steps == [8, 8, 5]
    assert result.game_loop == 117


@pytest.mark.parametrize("observed, terminal", [
    (151, False),  # Overshoot.
    (120, False),  # No progress.
    (119, False),  # Clock moved backwards.
    (150, True),   # Even the requested loop is invalid with a terminal result.
    (120, True),   # PySC2 substitutes its last observation on a terminal stub.
])
def test_advance_rejects_invalid_or_terminal_frames(observed, terminal):
    reply = NS(observation=NS(game_loop=observed), player_result=[object()] if terminal else [])
    controller = NS(step=lambda count: NS(simulation_loop=150),
                    observe=lambda **kwargs: reply,
                    status=NS(name="ended" if terminal else "in_replay"))
    with pytest.raises(SyncError, match=f"observed={observed}.*terminal={terminal}"):
        advance(controller, 120, 150)


@pytest.mark.parametrize("now, chunk", [(150, 48), (151, 48), (110, 0), (110, -1)])
def test_advance_rejects_invalid_initial_offsets_before_stepping(now, chunk):
    with pytest.raises(SyncError):
        advance(NS(), now, 150, chunk)


def test_confusion_matrix_and_brier():
    result = score([dict(dead=y) for y in [True, False, True, False]], [.9, .8, .4, .2])
    assert [result[x] for x in ("tp","fp","tn","fn")] == [1,1,1,1]
    assert result["brier"] == pytest.approx((.01 + .64 + .36 + .04)/4)
    assert result["accuracy"] == result["precision"] == result["recall"] == .5


def test_capture_restarts_once_without_mixing_samples(tmp_path, monkeypatch):
    from scripts import calibrate_battle as module
    protocol = pytest.importorskip("pysc2.lib.protocol")
    attempts = []

    def interrupted(replay, pid, folder, rate, render, *, observer):
        assert observer == bool(attempts)
        assert not list(folder.iterdir())
        attempts.append(render)
        (folder / "sample").write_text(str(len(attempts)))
        if len(attempts) == 1:
            raise protocol.ConnectionError("socket closed")
        raise SyncError("terminal")

    monkeypatch.setattr(module, "_capture_once", interrupted)
    with pytest.raises(SyncError, match="terminal"):
        module.capture(None, 1, tmp_path / "run", 22.4, render=True, diagnostic_retry=True)
    assert attempts == [True, False]
    assert next(tmp_path.glob("run.partial-*/sample")).read_text() == "1"
    assert (tmp_path / "run/sample").read_text() == "2"


def test_observer_alliances_follow_teams_and_omit_neutrals():
    from scripts.calibrate_battle import _observer_alliances
    raw = NS(units=[NS(owner=i) for i in (4, 2, 5, 16)])
    _observer_alliances(raw, {4: 2, 2: 1, 5: 2}, 4)
    assert [u.alliance for u in raw.units] == [1, 4, 2, 3]


def test_held_out_results_do_not_change_fitted_risk():
    rows = [dict(episode=e, dead=e%2 == 0, hold=None, focused=1.)
            for e in (1,1,2,3,4,4,5)]
    first = evaluate(rows)
    assert first["training_n"] == 4 and first["cutoff"] == 4
    assert first["scores"]["calibrated"]["n"] == 3
    assert rows[4]["risk"] == .25
    for r in rows[4:]:
        r["dead"] = not r["dead"]
    assert evaluate(rows)["risks"] == first["risks"]
    with pytest.raises(ValueError):
        evaluate(rows[:2])


def test_selection_uses_current_visible_ground_contact_only():
    def actor(x, alliance, owner, display=1):
        return NS(pos=NS(x=x,y=0), alliance=alliance, owner=owner, display_type=display,
                  health=20, is_hallucination=False, build_progress=1, unit_type=1,
                  is_flying=False, tag=x)
    types = {1:NS(name="Marine", weapons=[NS(type=1,damage=6)])}
    nearby, far = actor(2,1,2), actor(12,1,2)
    raw = NS(units=[nearby, far, actor(0,4,5,2)])
    assert choose(raw,types,2) is None
    raw.units.append(actor(0,4,5))
    assert choose(raw,types,2) is nearby
    nearby.is_flying = True
    assert choose(raw,types,2) is None
