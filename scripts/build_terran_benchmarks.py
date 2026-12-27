"""Offline build: match raw Faster tracker events to independently reviewed rank evidence."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from statistics import median
import hashlib
import json
import math
import re

# Only pin a file after independent review of official match-time team ladder records.
# Keys are the exact evidence file digests. Values are public source descriptions.
REVIEWED = {}
# Separate from official records. Independently checked against dated public snapshots.
HISTORY_MATCHED = {
    "ec7f0690944c1d8eca348cb569451f6b1b882a22e358dea622201e9c099608fd":
        "SC2 Pulse / US 69 / random 3v3 / bracketed observations",
    "2ca40bcb7863fc4e23a1d1442991c065dc9629a1defb7465ce5f4d9210883c2e":
        "SC2 Pulse / US 69 / random 3v3 / bracketed observations"
}
LEAGUES = ("Gold", "Platinum")
MIN_PLAYERS = 10  # conservative display rule, not statistical certification


def reviewed(path):
    if not path:
        return {}, None
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    source = REVIEWED.get(digest) or HISTORY_MATCHED.get(digest)
    if not source:
        raise ValueError("Unreviewed ladder evidence")
    records = {}
    for record in json.loads(raw):
        key = record["game"], record["player"]
        if key in records:
            raise ValueError("Conflicting or repeated rank evidence")
        records[key] = record
    return records, source


def rank(row, proof):
    if not proof or proof.get("league") not in LEAGUES:
        return None
    if any(proof.get(k) != row[k] for k in ("game", "player", "team", "start")):
        return None
    if proof.get("region") != "us" or proof.get("queue") != "3v3" or not proof.get("season"):
        return None
    if proof.get("team_type") not in ("random", "arranged") or not proof.get("ladder_id"):
        return None
    return proof["league"]


def summarize(rows):
    players = defaultdict(list)
    for row in rows:
        players[row["player"]].append(row["stats"])
    group = {"players":len(players), "games":len({r["game"] for r in rows})}
    if len(players) >= MIN_PLAYERS:
        per_player = [[median(col) for col in zip(*games)] for games in players.values()]
        group["values"] = list(map(median, zip(*per_player)))
        dates = sorted(r["start"][:10] for r in rows)
        group["dates"] = [dates[0], dates[-1]]
    return group


def build(data, evidence=None):
    records, source = reviewed(evidence)
    groups = {label:[] for label in ("local", *LEAGUES)}
    seen = set()
    for row in data["rows"]:
        key = row["game"], row["player"]
        if key in seen or key[0] == data["digest"] or key[1] == data["owner"]:
            continue
        if datetime.fromisoformat(row["start"]) >= datetime.fromisoformat(data["start"]):
            continue
        if len(row["stats"]) != 4 or not all(type(x) in (float,int) and math.isfinite(x) and x >= 0 for x in row["stats"]):
            continue
        seen.add(key)
        groups["local"].append(row)
        label = rank(row, records.get(key))
        if label:
            groups[label].append(row)
    return dict(digest=data["digest"], pid=data["pid"], patch=data["patch"], source=source,
                minimum=MIN_PLAYERS, groups={k:summarize(v) for k,v in groups.items()})


def race_history(data, games, evidence, race, cutoff):
    """Build a frozen 3v3 reference. Export aggregates only, never the original player's notes."""
    if race not in ("Protoss", "Zerg") or data["patch"] != "5.0.17.98745":
        raise ValueError("Unsupported race or patch")
    records, source = reviewed(evidence)
    limit = datetime.fromisoformat(cutoff).timestamp()
    groups = {name: [] for name in ("local", *LEAGUES)}
    seen = set()
    for row in data["rows"]:
        if row["race"] != race or row["player"] == data["owner"]:
            continue
        key = row["game"], row["player"]
        end = datetime.fromisoformat(games[key[0]]["end"]).timestamp()
        if key in seen or end >= limit:
            continue
        series = row["series"]
        if ([s[0] for s in series] != [1, *range(160, 6721, 160)] or
                any(len(s) != 5 or any(type(x) not in (int,float) or not math.isfinite(x) or x < 0 for x in s) for s in series)
                or series[-1][1:] != row["stats"]):
            raise ValueError("Invalid opening series")
        seen.add(key)
        groups["local"].append(row)
        match = records.get(key)
        label = rank(row, match)
        if label and end + match["after"] < limit:
            groups[label].append(row)
    summary = {k:summarize(v) for k,v in groups.items()}
    curves = {}
    for label in LEAGUES:
        if "values" not in summary[label]:
            continue
        players = defaultdict(list)
        for row in groups[label]:
            players[row["player"]].append(row["series"])
        curves[label] = [[loop, *(median(median(game[i][j] for game in games_by_player)
                                    for games_by_player in players.values()) for j in (1,2,3))]
                         for i,loop in enumerate([1, *range(160,6721,160)])]
        if curves[label][-1][1:] != summary[label]["values"][:3]:
            raise ValueError("Incorrect endpoint")
    return dict(race=race, cutoff=cutoff, patch=data["patch"], minimum=MIN_PLAYERS,
                groups=summary, curves=curves, source=source)


def extract(case, pid, base, library):
    import sc2reader
    if not re.fullmatch("[0-9a-f]{16}", case):
        raise ValueError("Invalid case")
    case = base / case
    counts = Counter()
    read=lambda f: sc2reader.load_replay(str(f),load_level=3,load_map=False)
    target=case/'replay.SC2Replay'
    digest=lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
    subject=read(target)
    if subject.player[pid].play_race != "Terran": raise ValueError("Terran target required")
    owner=subject.player[pid].toon_handle
    if not owner or subject.type!="3v3" or subject.speed!="Faster" or not subject.is_ladder or subject.region!="us": raise ValueError("Unsupported target")
    token=lambda s:hashlib.sha256(str(s).encode()).hexdigest()
    seen={digest(target)}
    rows=[]

    for f in [*base.glob('*/replay.SC2Replay'),*library.rglob('*.SC2Replay')]:
        try:
            if f.stat().st_size>40*1024*1024: continue
            key=digest(f)
            if key in seen:continue
            seen.add(key)
            r=sc2reader.load_replay(str(f),load_level=2,load_map=False)
            if r.release_string!=subject.release_string or r.region!='us' or not r.is_ladder or r.type!='3v3' or r.speed!='Faster' or len(r.players)!=6 or r.frames<=6720:continue
            if r.start_time>=subject.start_time:counts['later']+=1;continue
            r=read(f)
            counts['matches']+=1
            for p in r.players:
                if not p.toon_handle or p.toon_handle==owner or p.name==subject.player[pid].name or p.play_race!='Terran':continue
                events=[e for e in r.tracker_events if e.name=='PlayerStatsEvent' and e.pid==p.pid and e.frame==6720]
                if len(events)!=1:continue
                e=events[0]
                team=sorted(token(x.toon_handle) for x in r.players if x.team.number==p.team.number)
                if len(set(team))!=3:continue
                rows.append(dict(game=key,player=token(p.toon_handle),team=team,start=r.start_time.isoformat(),stats=[e.food_used,e.workers_active_count,e.minerals_collection_rate,e.minerals_current]))

        except Exception as ex:counts[type(ex).__name__]+=1

    print(counts)
    return dict(digest=digest(target),pid=pid,owner=token(owner),patch=subject.release_string,
                start=subject.start_time.isoformat(),rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("case")
    parser.add_argument("pid",type=int)
    parser.add_argument("output",type=Path)
    parser.add_argument("--evidence",type=Path)
    args = parser.parse_args()
    docs = Path.home() / "Documents"
    cohort = extract(args.case,args.pid,docs/"SC2 Master Coach/Replays",docs/"StarCraft II")
    args.output.write_text(json.dumps(build(cohort,args.evidence),allow_nan=False),encoding="utf-8")


# Frozen US random 3v3 observations. Pin only after independent rank and replay checks.
PHASE_EVIDENCE = "a62b663dd4ff03ee0d50257fc6292a1bfc3143e88ee9d0e86501cb2f6aee3bd5"


def phase_reference(path, cutoff, race):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PHASE_EVIDENCE:
        raise ValueError("Unreviewed checkpoint evidence")
    return phase_groups(json.loads(raw), cutoff, race)


def phase_groups(rows, cutoff, race):
    """One vote per player per clock. Later exits do not erase earlier observations."""
    if race not in ("Terran", "Protoss", "Zerg"):
        raise ValueError("Unsupported race")
    limit = datetime.fromisoformat(cutoff).timestamp()
    eligible = []
    seen = set()
    for row in rows:
        if row["race"] != race or row["after"] >= limit:
            continue
        key = row["game"], row["player"]
        if key in seen or row["league"] not in LEAGUES or row["season"] not in (68,69) or row["build"] not in ("5.0.17.98310","5.0.17.98745"):
            raise ValueError("Invalid or duplicate player record")
        seen.add(key)
        eligible.append(row)
    result = dict(cutoff=cutoff, race=race, patch="5.0.17.98745", minimum=MIN_PLAYERS, clocks={}, curves={})
    for minute in (5,10,15):
        tick = minute * 1344
        groups = result["clocks"][str(minute)] = {}
        active = [x for x in eligible if str(minute) in x["at"] and x["leave"] > tick]
        labels = defaultdict(set)
        for x in active:
            labels[x["player"]].add(x["league"])
        for label in LEAGUES:
            pool = [x for x in active if x["league"] == label]
            exact = [x for x in pool if x["build"] == result["patch"]]
            n = len({x["player"] for x in exact})
            sample = exact if n >= MIN_PLAYERS else [x for x in pool if len(labels[x["player"]]) == 1]
            selected = []
            for x in sample:
                values = x["at"][str(minute)]
                if len(values) != 4 or any(type(v) not in (int,float) or not math.isfinite(v) or v < 0 for v in values):
                    raise ValueError("Invalid checkpoint")
                selected.append(dict(game=x["game"],player=x["player"],stats=values,start=x["start"]))
            group = groups[label] = dict(summarize(selected), exact=n, scope="build" if n>=MIN_PLAYERS else "patch")
            if minute != 5 or "values" not in group:
                continue
            players = defaultdict(list)
            for x in sample:
                players[x["player"]].append(x["curve"])
            ticks = [1,*range(160,6721,160)]
            if any([v[0] for v in x["curve"]] != ticks for x in sample):
                continue
            series = [[t, *(median(median(g[i][k] for g in games) for games in players.values())
                            for k in (1,2,3))] for i,t in enumerate(ticks)]
            if series[-1][1:] != group["values"][:3]:
                raise ValueError("Curve does not match checkpoint")
            result["curves"][label] = series
    return result
