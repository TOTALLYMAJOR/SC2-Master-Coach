import json

import pytest

from scripts.validate_matches import validate_matches


def _folder(tmp_path, key, rows, *, training=False):
    folder = tmp_path / key
    folder.mkdir()
    digest = key * 64
    meta = dict(rate=16, duration=416, last_loop=320, digest=digest, complete=True)
    audit = dict(samples=10, digest=digest, evaluation=None, excluded_episodes=[])
    if training:
        meta.update(rate=22.4, duration=18000, last_loop=16442)
        del meta["complete"], audit["digest"]
        audit.update(samples=367, evaluation=dict(
            cutoff=3, training_n=2, training_deaths=1,
            risks={"(False, False)": 1 / 3, "(True, True)": 2 / 3}))
    audit["rows"] = [
        dict(loop=round((1 + 4*i) * 2 * meta["rate"]), episode=i+1, dead=dead,
             hold=hold, focused=focused, risk=1-int(dead))
        for i, (dead, hold, focused) in enumerate(rows)
    ]
    audit["skipped"] = {"no_contact": audit["samples"] - len(rows)}
    (folder / "metadata.json").write_text(json.dumps(meta))
    (folder / "audit.json").write_text(json.dumps(audit))
    return folder


@pytest.fixture
def training(tmp_path):
    # Third episode is held out. Its bucket must use the original prior on new matches.
    return _folder(tmp_path, "a", [(False, None, None), (True, 1, 2), (True, 1, None)], training=True)


def test_frozen_independent_matches(training, tmp_path):
    first = _folder(tmp_path, "b", [(True, 1, 2), (False, None, None)])
    second = _folder(tmp_path, "c", [(False, 1, None)])
    report = validate_matches(training, [first, second])
    assert report["training"]["prior"] == report["threshold"] == .5
    assert report["training"]["n"] == 2
    assert [m["scores"]["calibrated"]["n"] for m in report["matches"]] == [2, 1]
    scores = report["pooled"]
    assert scores["calibrated"] == pytest.approx(dict(
        n=3, deaths=1, tp=1, fp=1, tn=1, fn=0, accuracy=2/3, recall=1,
        precision=.5, brier=(2/9 + .25)/3))
    assert scores["hold"]["brier"] == pytest.approx(1/3)
    assert scores["focused"]["brier"] == 0
    assert scores["training_rate"]["brier"] == .25
    assert scores["always_survives"]["precision"] is None
    assert report["matches"][1]["scores"]["calibrated"]["recall"] is None


@pytest.mark.parametrize("issue", ["prefix", "partial", "truncated", "wrong_digest", "reuse",
                                   "duplicate", "fit", "filtered", "altered_risk", "observer"])
def test_external_validation_rejects_ineligible_matches(training, tmp_path, issue):
    case = _folder(tmp_path, "b", [(True, 1, 2)])
    if issue in ("fit", "filtered", "altered_risk"):
        path = (training if issue == "altered_risk" else case) / "audit.json"
        data = json.loads(path.read_text())
        if issue == "fit":
            data["evaluation"] = {"training_n": 1}
        elif issue == "filtered":
            data["excluded_episodes"] = [2]
        else:
            data["evaluation"]["risks"]["(True, True)"] = .9
        path.write_text(json.dumps(data))
    meta = json.loads((case / "metadata.json").read_text())
    if issue == "observer":
        meta["perspective"] = "observer"
    if issue == "partial":
        meta["complete"] = False
    elif issue == "truncated":
        meta["last_loop"] = 288
    elif issue == "wrong_digest":
        meta["digest"] = "f"*64
    elif issue == "reuse":
        meta["digest"] = "a"*64
        audit = json.loads((case / "audit.json").read_text())
        audit["digest"] = meta["digest"]
        (case / "audit.json").write_text(json.dumps(audit))
    (case / "metadata.json").write_text(json.dumps(meta))
    tests = {"duplicate": [case, case], "prefix": [training]}.get(issue, [case])
    with pytest.raises(ValueError):
        validate_matches(training, tests)
