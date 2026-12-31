"""Offline, research-only battle accuracy audit. Outputs never feed the coaching UI."""
from collections import Counter
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path

import sc2_frame_capture as renderer


class SyncError(RuntimeError):
    pass


def advance(controller, now, target, chunk=48):
    """Use the observed clock. Retry a short step only while it makes progress."""
    if now >= target or chunk <= 0:
        raise SyncError("Expected a future target and positive step size")
    while now < target:
        step = controller.step(min(chunk, target - now))
        reply = controller.observe(disable_fog=False)
        obs = reply.observation
        if reply.player_result or not now < obs.game_loop <= target:
            raise SyncError(f"from {now} to {target}, step={getattr(step, 'simulation_loop', None)}, "
                            f"observed={obs.game_loop}, status={controller.status.name}, "
                            f"terminal={bool(reply.player_result)}")
        now = obs.game_loop
    return obs


def capture(replay, pid, folder, rate, render=True, *, observer=False, diagnostic_retry=False):
    """Retry a disconnected or desynchronized runtime once, always from zero."""
    from pysc2.lib.protocol import ConnectionError as ReplayDisconnected
    from uuid import uuid4

    folder.mkdir(exist_ok=False)
    try:
        _capture_once(replay, pid, folder, rate, render, observer=observer)
    except (ReplayDisconnected, SyncError) as exc:
        partial = folder.with_name(f"{folder.name}.partial-{uuid4().hex}")
        folder.rename(partial)
        if diagnostic_retry and isinstance(exc, ReplayDisconnected) and not observer:
            observer = True
            print("Player connection lost. Observer diagnostic only, excluded from player scoring.",
                  flush=True)
        print(f"Replay interrupted ({exc}). Restarting from zero. Partial data: {partial}",
              flush=True)
        folder.mkdir(exist_ok=False)
        _capture_once(replay, pid, folder, rate, not observer, observer=observer)


def _capture_once(replay, pid, folder, rate, render, *, observer=False):
    req = renderer.CaptureRequest(replay, folder, 0, pid, width=640, height=360)
    with renderer._replay_controller(req, clip=True, render=render, observer=observer) as runtime:
        controller, info, source = runtime[:3]
        duration = info.game_duration_loops
        (folder / "data.bin").write_bytes(controller.data_raw().SerializeToString())
        now = controller.observe().observation.game_loop
        failure = None
        for i in range(1, int(duration / (2 * rate)) + 1):
            t = round(i * 2 * rate)
            if t + math.ceil(rate * 6) > duration:
                break
            try:
                obs = advance(controller, now, t)
            except SyncError as exc:
                failure = str(exc)
                break
            now = t
            (folder / f"{t}.bin.gz").write_bytes(gzip.compress(obs.raw_data.SerializeToString(), 1))
            (folder / f"{t}.grid").write_bytes(controller.game_info().start_raw.pathing_grid.SerializeToString())
            if i % 100 == 0:
                print("Verified through loop", now, flush=True)
        (folder / "metadata.json").write_text(json.dumps(dict(
            duration=duration, rate=rate, pid=pid, last_loop=now, complete=failure is None,
            failure=failure, rendered=render, perspective="observer" if observer else "player",
            digest=hashlib.sha256(source).hexdigest())))
        if failure:
            raise SyncError(failure)


def choose(raw, types, pid):
    """One current target per sample. Never read later deaths or identities here."""
    units = [u for u in raw.units if u.display_type == 1 and u.unit_type in types
             and u.alliance in (1, 2, 4) and u.health > 0 and not u.is_hallucination
             and u.build_progress >= 1]
    threats = [u for u in units if u.alliance == 4 and
               (types[u.unit_type].name == "LocustMPFlying" or
                any(w.type in (1, 3) and w.damage > 0 for w in types[u.unit_type].weapons))]
    if not threats:
        return None
    def proximity(u):
        return min(math.hypot(u.pos.x-v.pos.x, u.pos.y-v.pos.y) for v in threats)
    focus = min((u for u in units if u.owner == pid and not u.is_flying),
                key=lambda u: (proximity(u), u.tag), default=None)
    return focus if focus and proximity(focus) <= 8 else None


def forecast(raw, grid, types, focus, pid, rate):
    # Match the production snapshot filter and both target policies. The identity
    # is fixed from current contact, never from the recorded victim list.
    identity = (None, None, None, None, focus.tag & 0xffffffff, types[focus.unit_type].name)
    battle = renderer._battle(raw, grid, types, identity, rate, pid, {})
    if not battle or "branches" not in battle:
        return None
    return {key: battle["branches"][key]["death_time"] for key in ("hold", "focused")}


def score(rows, probabilities):
    actual = [r["dead"] for r in rows]
    tp = sum(p >= .5 and y for p, y in zip(probabilities, actual))
    fp = sum(p >= .5 and not y for p, y in zip(probabilities, actual))
    fn = sum(actual) - tp
    n = len(actual)
    return dict(n=n, deaths=sum(actual), tp=tp, fp=fp, fn=fn, tn=n-tp-fp-fn,
                accuracy=(n-fp-fn)/n, recall=tp/(tp+fn) if tp+fn else None,
                precision=tp/(tp+fp) if tp+fp else None,
                brier=sum((p-y)**2 for p,y in zip(probabilities,actual))/n)


def evaluate(rows):
    episodes = sorted({r["episode"] for r in rows})
    if len(episodes) < 2:
        raise ValueError("Need at least two independent contact episodes")
    cutoff = episodes[max(1, int(.6 * len(episodes)))]
    train = [r for r in rows if r["episode"] < cutoff]
    test = [r for r in rows if r["episode"] >= cutoff]
    def bucket(row):
        return tuple(row[key] is not None for key in ("hold", "focused"))
    prior = sum(r["dead"] for r in train)/len(train)
    calibration = {}
    for key in {bucket(r) for r in train}:
        group = [r for r in train if bucket(r) == key]
        # Shrink sparse groups toward the training prevalence with two pseudo-observations.
        calibration[key] = (sum(r["dead"] for r in group) + 2 * prior)/(len(group)+2)
    for r in test:
        r["risk"] = calibration.get(bucket(r), prior)
    predictors = {"always_survives": [0]*len(test), "training_rate": [prior]*len(test),
                  "calibrated": [r["risk"] for r in test]}
    for key in ("hold", "focused"):
        predictors[key] = [int(r[key] is not None) for r in test]
    return dict(training_episodes=sum(e < cutoff for e in episodes),
                test_episodes=sum(e >= cutoff for e in episodes), cutoff=cutoff,
                training_n=len(train), training_deaths=sum(r["dead"] for r in train),
                risks={str(k):v for k,v in calibration.items()},
                scores={k:score(test, v) for k,v in predictors.items()})


def _observer_alliances(raw, teams, pid):
    """Observer units have no player-relative allegiance. Keep neutral objects out."""
    for unit in raw.units:
        if unit.owner not in teams:
            unit.alliance = 3
        elif unit.owner == pid:
            unit.alliance = 1
        else:
            unit.alliance = 2 if teams[unit.owner] == teams[pid] else 4


def audit(replay, folder, excluded, independent=False):
    from s2clientprotocol import sc2api_pb2, common_pb2, raw_pb2
    import sc2reader
    meta = json.loads((folder / "metadata.json").read_text())
    if hashlib.sha256(replay.read_bytes()).hexdigest() != meta["digest"]:
        raise ValueError("Telemetry belongs to a different replay")
    rate, pid = meta["rate"], meta["pid"]
    types = {u.unit_id:u for u in sc2api_pb2.ResponseData.FromString(
        (folder / "data.bin").read_bytes()).units}
    game = sc2reader.load_replay(str(replay), load_level=4, load_map=False)
    perspective = meta.get("perspective", "player")
    if perspective not in ("player", "observer"):
        raise ValueError("Unknown capture perspective")
    if perspective == "observer":
        if not independent:
            raise ValueError("Observer data is diagnostic only and cannot fit player risks")
        teams = {p.pid: p.team.number for p in game.players}
    if independent:
        if not meta.get("complete") or excluded:
            raise ValueError("Independent tests require a complete unfiltered capture")
        if len(game.players) != 6 or sorted(Counter(p.team.number for p in game.players).values()) != [3,3]:
            raise ValueError("Independent test requires a 3v3 match")
    if game.frames != meta["duration"] or not any(p.pid == pid for p in game.players):
        raise ValueError("Replay duration or player mismatch")
    deaths = {e.unit.id:e.frame for e in game.tracker_events if e.name == "UnitDiedEvent"
              and e.unit and getattr(e.unit.owner, "pid", None) == pid}
    if not deaths:
        raise ValueError("No player death events found")
    rows, intervals, skipped = [], {}, Counter()
    last_contact = last_sample = -math.inf
    episode = 0
    count = 0
    for i in range(1, int(game.frames / (2*rate))+1):
        loop = round(i * 2 * rate)
        if loop + math.ceil(rate * 6) > game.frames or loop > meta.get("last_loop", game.frames):
            break
        count += 1
        raw = raw_pb2.ObservationRaw.FromString(gzip.decompress(
            (folder / f"{loop}.bin.gz").read_bytes()))
        if perspective == "observer":
            _observer_alliances(raw, teams, pid)
        focus = choose(raw, types, pid)
        if focus is None:
            skipped["no_contact"] += 1
            continue
        if loop - last_contact > 12 * rate:
            episode += 1
            intervals[episode] = [loop, loop]
        last_contact = loop
        intervals[episode][1] = loop
        if loop - last_sample < 6 * rate:
            skipped["overlap"] += 1
            continue
        grid = common_pb2.ImageData.FromString((folder / f"{loop}.grid").read_bytes())
        prediction = forecast(raw, grid, types, focus, pid, rate)
        if prediction is None:
            skipped["unsupported"] += 1
            continue
        last_sample = loop
        death = deaths.get(focus.tag & 0xffffffff)
        if death is not None and death <= loop:
            raise ValueError("Observed unit already marked dead")
        dead = death is not None and death - loop <= 6*rate
        rows.append(dict(episode=episode, loop=loop, unit=types[focus.unit_type].name,
                         tag=focus.tag & 0xffffffff, dead=dead, **prediction))
    excluded_episodes = [e for e, (a,b) in intervals.items()
                         if any(a - 6*rate <= t <= b + 6*rate for t in excluded)]
    kept = [r for r in rows if r["episode"] not in excluded_episodes]
    skipped["previously_reviewed"] = len(rows)-len(kept)
    assert len(kept) + sum(skipped.values()) == count
    if independent and meta["last_loop"] + 2*rate + math.ceil(6*rate) <= game.frames:
        raise ValueError("Independent capture ended early")
    return dict(samples=count, skipped=skipped, excluded_episodes=excluded_episodes, perspective=perspective,
                digest=meta["digest"], intervals=intervals,
                evaluation=None if independent else evaluate(kept), rows=kept)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    parser.add_argument("folder", type=Path, help="Private local telemetry folder")
    parser.add_argument("--capture-player", type=int, help="Start a local SC2 replay and create folder")
    parser.add_argument("--rate", type=float, choices=[16, 22.4], default=22.4)
    parser.add_argument("--exclude-loop", type=int, action="append", default=[])
    parser.add_argument("--independent", action="store_true", help="Score against frozen training later")
    parser.add_argument("--observer", action="store_true",
                        help="Bypass player-view crashes with a separate full-vision diagnostic capture")
    args = parser.parse_args()
    if args.observer and (not args.independent or args.capture_player is None):
        parser.error("--observer requires --independent and --capture-player")
    if args.capture_player is not None:
        capture(args.replay, args.capture_player, args.folder, args.rate,
                render=not args.observer, observer=args.observer, diagnostic_retry=args.independent)
    report = audit(args.replay, args.folder, args.exclude_loop, args.independent)
    (args.folder/"audit.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k:v for k,v in report.items() if k != "rows"}))
