"""First sustained gap against an offline, player-weighted 3v3 sample."""
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import json
import math

TREND_HASH = "25dad7dee352257e27a7bf999a5b2e599bf105963775b8cd7dfa602c985f9430"


def reference(analysis, race):
    replay = analysis["replay"]
    if (replay.get("category") != "Ladder" or replay.get("type") != "3v3"
            or replay.get("release") != "5.0.17.98745"
            or analysis.get("source", {}).get("evidence_class") != "observed_replay"):
        return None
    try:
        raw = Path(__file__).with_name("league-trends.json").read_bytes()
        date = datetime.fromisoformat(replay["date"])
        if sha256(raw).hexdigest() != TREND_HASH or not date.tzinfo:
            return None
        start = date.timestamp() - replay["duration_seconds"]
        return next((s for s in json.loads(raw).get(race, [])
                     if s["race"] == race and s["patch"] == replay["release"]
                     and datetime.fromisoformat(s["cutoff"]).timestamp() < start), None)
    except (OSError, ValueError, KeyError, TypeError):
        return None


def first_gap(stats, ref, league, limit):
    # Runs may cross checkpoints. Never bridge missing ticks or mix metrics.
    samples = {}
    for row in stats:
        second = row.get("second")
        if type(second) is int:
            samples[second] = None if second in samples else row
    runs = [[], []]
    checked = 0
    for minute in ("5", "10", "15"):
        group = ref["clocks"][minute][league]
        for loop, supply, workers in group.get("trend", []):
            if loop > limit:
                break
            s = samples.get(loop // 16)
            if (loop != checked + 160 or group["players"] < 10 or not s or
                    any(type(s.get(k)) not in (float, int) or not math.isfinite(s[k])
                        or s[k] < 0 for k in ("workers", "food_used", "food_made", "minerals"))):
                return {"through": checked}
            checked = loop
            for run, key, target, delta in zip(runs, ("food_used", "workers"), (supply, workers), (3, 2)):
                if target - s[key] < delta:
                    run.clear()
                    continue
                run.append((loop, s[key], target, group["players"], group["scope"]))
                if len(run) == 4:
                    first, actual, median, players, scope = run[0]
                    return dict(loop=first, through=loop, metric=key, actual=actual,
                                median=median, players=players, scope=scope)
    return {"through": checked}


def context(own, gap, race):
    t = gap["loop"] // 16
    rows = [s for s in own["stats"] if t-20 <= s["second"] <= t+30]
    s = next(r for r in rows if r["second"] == t)
    events = [e for e in own.get("combat_events", []) if t-20 <= e["second"] <= t+30]
    losses = sum(e["kind"] == "died" and e["category"] == "worker" for e in events)
    units = sum(e["kind"] == "born" and e["category"] == "army" for e in events)
    cap = sum(0 < r["food_made"] <= r["food_used"] for r in rows)
    facts = [f'{s["minerals"]:,} minerals banked at onset']
    if losses:
        facts.append(f"{losses} worker deaths in the window")
    if cap:
        facts.append(f"at the supply cap in {cap} samples")
    if not units:
        facts.append("no army units recorded as born in the window")
    if cap and s["food_made"] < 200:
        action = {"Zerg": "Start an Overlord before the next larva cycle.",
                  "Terran": "Start the next Depot before the last two supply slots fill.",
                  "Protoss": "Start a Pylon before the next production cycle."}[race]
    elif gap["metric"] == "workers":
        action = {"Zerg": "Check injects and use the next safe larva cycle for Drones.",
                  "Protoss": "Check each Nexus for gaps in Probe production.",
                  "Terran": "Check each Command Center for gaps in SCV production."}[race]
    else:
        action = {"Zerg": "Check injects and spend available larvae on reinforcements.",
                  "Protoss": "Check Gateway queues and warp-ins. If queues are full, add production sooner.",
                  "Terran": "Check production queues and reinforce before the next fight."}[race]
    if losses:
        action += " Pull exposed workers to safety and replace losses."
    return dict(observed=" / ".join(facts), action=action)


def add_reviews(analysis, learning, pid, fps, limit, moments):
    player = next(p for p in analysis["players"] if str(p["pid"]) == str(pid))
    race = player.get("race")
    own = analysis.get("analysis_by_player", {}).get(str(pid)) or {}
    ref = reference(analysis, race) if fps == 22.4 else None
    if not ref or str(own.get("pid")) != str(pid) or not own.get("stats"):
        return
    reviews = learning["first_gaps"] = {}
    for league in ("Gold", "Platinum"):
        gap = reviews[league] = first_gap(own["stats"], ref, league, limit)
        if "loop" in gap:
            gap.update(context(own, gap, race))
            moments.setdefault((gap["loop"], gap["through"]), []).append(league + " sustained gap")
