import hashlib
import json
import pytest
from scripts import build_terran_benchmarks as bm


def test_require_reviewed_rank_and_match_identity(tmp_path, monkeypatch):
    row = dict(game="abc", player="one", team=["one","two","three"], start="2026-12-01T00:00:00Z")
    proof = dict(**row, league="Gold", queue="3v3", region="us", team_type="random",
                 season="test", ladder_id="test")
    path = tmp_path / "fixture.json"
    path.write_text(json.dumps([proof]))
    with pytest.raises(ValueError):
        bm.reviewed(path)
    monkeypatch.setattr(bm, "REVIEWED", {hashlib.sha256(path.read_bytes()).hexdigest():"test"})
    assert bm.rank(row, bm.reviewed(path)[0]["abc","one"]) == "Gold"
    for key in ["player","game","team","start","queue","region","team_type","season","ladder_id"]:
        assert bm.rank(row, dict(proof, **{key:None})) is None
    assert bm.rank(row,dict(proof, league="Platinum")) == "Platinum"
    assert bm.rank(row,dict(proof, league="Diamond")) is None


def test_one_vote_per_player_and_no_leakage():
    def row(game, player, value):
        return dict(game=game, player=player, stats=[value]*4, start="2026-12-01T00:00:00Z")
    rows = [row(i,i,i) for i in range(11)]
    data = dict(owner=500, digest=600, pid=2, patch="test", start="2026-12-02T00:00:00Z", rows=rows)
    rows.extend([row(600,18,999),row(25,500,999),row(1,1,999),row(20,10,100),
                 dict(row(26,17,999),start=data["start"])])
    groups = bm.build(data)["groups"]
    assert groups["local"]["values"] == [5]*4
    assert groups["local"]["games"] == 12
    assert groups["local"]["players"] == 11
    assert "values" not in groups["Gold"] and "values" not in groups["Platinum"]
    assert "values" not in bm.summarize(rows[:9])

def test_phase_exact_cutoff_exit_weight_and_threshold():
    rows = [dict(game=str(i), player=str(i), season=69, build='5.0.17.98745', race='Protoss',
                 league='Gold', after=1, leave=20161, at={'10':[i,40,900,200],'15':[i,40,900,200]},
                 start='2026-12-01T00:00:00Z') for i in range(10)]
    rows[9]['leave']=20160
    rows.append(dict(rows[0],game='repeat',at={'10':[0,40,900,200]}))
    rows.append(dict(rows[0],game='later',player='later',after=2000000000))
    rows.append(dict(rows[0],game='other',player='other',race='Terran'))
    def clocks():
        return bm.phase_groups(rows,'2026-12-26T00:00:00Z','Protoss')['clocks']
    c=clocks()
    assert c['10']['Gold']['values'][0]==4.5
    assert c['15']['Gold']['players']==9 and 'values' not in c['15']['Gold']
    rows.append(dict(rows[0],game='earlier',player='old',build='5.0.17.98310',season=68))
    assert clocks()['15']['Gold']['scope']=='patch'
    assert clocks()['10']['Gold']['scope']=='build'
    assert 'values' in clocks()['15']['Gold']
    rows.append(rows[0])
    with pytest.raises(ValueError):
        clocks()
