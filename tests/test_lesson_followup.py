"""Controlled parser facts through the browser follow-up evaluator. No personal replay files."""
import json
from pathlib import Path
import subprocess

from replay_intelligence import build_case_learning_summary, build_player_hard_data


def _duel(case_id, slot, day, block_at, *, early_bank=False):
    source = {"parser": "fixture", "evidence_class": "observed_replay", "digest_sha256": case_id[0] * 64}
    meta = {"map": "Practice LE", "release": "5.0.16", "type": "1v1",
            "duration_seconds": 360, "date": f"2026-01-{day:02d} 10:00:00"}
    players = [{"pid": slot, "name": "Fixture", "team": 1, "race": "Protoss"},
               {"pid": 3-slot, "name": "Opponent", "team": 2, "race": "Terran"}]
    samples = [
        {"second": t, "workers": 12 + t // 10, "bases": 1,
         "minerals": 1100 if early_bank and 30 <= t <= 60 else 200,
         "food_used": 30 if t in (block_at, block_at + 10) else 20, "food_made": 30}
        for t in range(0, 361, 10)
    ]
    facts = build_player_hard_data(replay=meta, player=players[0], matchup="PvT",
                                   resource_samples=samples, build_events=[], source=source)
    analysis = {"players": players, "analysis_by_player": {str(slot): {"hard_data": facts}},
                "source": source, "replay": meta}
    return {"manifest": {"case_id": case_id, "digest_sha256": source["digest_sha256"]},
            "selected_player_pid": str(slot), "selection_authority": "player_report",
            "analysis": analysis, "learning": build_case_learning_summary(analysis, [], str(slot))}


def test_duel_preserves_the_saved_measure_even_when_another_signal_ranks_first():
    first = _duel("a", 1, 1, 40)
    later = _duel("b", 2, 2, 80, early_bank=True)
    assert first["learning"]["one_priority_correction"]["code"] == "SUPPLY_BLOCK_EXPOSURE"
    assert later["learning"]["one_priority_correction"]["code"] == "MINERAL_FLOAT_EXPOSURE"
    signals = later["learning"]["current_first_five_signals"]
    assert signals["anchors"]["SUPPLY_BLOCK_EXPOSURE"]["start_second"] == 80
    script = """
      import {readFileSync} from "node:fs";
      import {correctionDrill, replayFollowup} from "./static/master-intel/routes/replay.js";
      const [a,b] = JSON.parse(readFileSync(0, "utf8"));
      const drill = correctionDrill(a.analysis, "a", "1", a.learning, a.manifest);
      const result = replayFollowup(b.analysis, "b", "2", b.learning, drill, b.manifest, a, b.selection_authority);
      process.stdout.write(JSON.stringify(result));
    """
    result = subprocess.run(["node", "--input-type=module", "-e", script],
                            cwd=Path(__file__).resolve().parents[1], check=True,
                            text=True, encoding="utf-8", input=json.dumps([first, later]), capture_output=True)
    check = json.loads(result.stdout)
    assert check["status"] == "needs-report"
    assert check["title"] == "Supply block · 0:40 → 1:20"
    assert "40 seconds later" in check["detail"]
