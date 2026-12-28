"""Observed, player-specific review windows in SC2 simulation loops."""

from league_gaps import add_reviews
from replay_intelligence import (
    _hard_data_for_player, _qualifying_first_five_signals, _team_facts_error,
    _team_loss_review, _teamwork, three_v_three_eligibility,
)

OPENING_LABELS = {
    "WORKER_CONTINUITY_STALL": "Worker count plateau",
    "MINERAL_FLOAT_EXPOSURE": "Mineral bank",
    "SUPPLY_BLOCK_EXPOSURE": "Supply block",
    "PRODUCTION_IDLE_EXPOSURE": "Production pause",
}


def _clock(replay):
    # sc2reader floors both frame/16 (tracker) and frame/game_fps (game).
    # Their possible frame intervals must intersect for exactly one clock.
    tracker, game = replay.get("tracker_duration_seconds"), replay.get("duration_seconds")
    if any(type(t) is not int or t <= 0 for t in (tracker, game)) or game > 8 * 3600:
        return None
    build = replay.get("build")
    rates = [80, 112] if type(build) is not int else [112 if build >= 34784 else 80]
    # Integer fifths avoid rounding outside either interval at fractional fps.
    clocks = []
    for fifths in rates:
        first = max(16 * tracker, (game * fifths + 4) // 5)
        if first < 16 * (tracker + 1) and first * 5 < (game + 1) * fifths:
            clocks.append((fifths / 5, first))
    return clocks[0] if len(clocks) == 1 else None


def lesson_moment(analysis, learning, pid):
    """One short window per player. Tracker seconds are 16 loops, even on Faster."""
    source = analysis.get("source") or {}
    digest = source.get("digest_sha256")
    if (not pid or source.get("evidence_class") != "observed_replay"
            or not isinstance(digest, str) or len(digest) != 64
            or str(learning.get("selected_player_pid", pid)) != str(pid)
            or not any(str(p.get("pid")) == str(pid) for p in analysis.get("players", []))):
        return None
    report = (analysis.get("analysis_by_player") or {}).get(str(pid)) or {}
    facts = (report.get("hard_data") or {}).get("fact_envelope") or {}
    if (str((facts.get("player") or {}).get("pid")) != str(pid)
            or (facts.get("source") or {}).get("digest_sha256") != digest):
        return None
    replay = analysis.get("replay") or {}
    if "tracker_duration_seconds" in replay:
        clock = _clock(replay)
        if not clock:
            return None
        rate, limit = clock
    else:
        # Older solo reports omit tracker_duration_seconds. The game build
        # determines the same speed as _clock. Capture checks the true last loop.
        seconds, build = replay.get("duration_seconds"), replay.get("build")
        if type(seconds) is not int or not 0 < seconds <= 28800 or type(build) is not int or build <= 0:
            return None
        rate = 22.4 if build >= 34784 else 16.0
        limit = int(seconds * rate)

    correction = learning.get("one_priority_correction") or {}
    anchor = correction.get("evidence_anchor") or {}
    start, stop = anchor.get("start_second"), anchor.get("end_second")
    label = OPENING_LABELS.get(correction.get("code"))
    if (not label or correction.get("status") != "provisional" or anchor.get("status") != "calculated"
            or type(start) is not int or type(stop) is not int or not 0 < start <= stop <= 300
            or start * 16 > limit):
        # A neutral review uses a real observation, never an invented mistake.
        stamps = [row["second"] for key in ("resource_samples", "events")
                  for row in facts.get(key) or [] if isinstance(row, dict)
                  and row.get("evidence_class") == "observed_replay"
                  and type(row.get("second")) is int and 0 < row["second"] * 16 <= limit]
        if not stamps:
            return None
        start = min(stamps, key=lambda t: (abs(t - 40), t))
        label = "Opening review"
    loop = start * 16
    return {"label": label, "loops_per_second": rate,
            "start_loop": max(0, loop - round(10 * rate)),
            "end_loop": min(limit, loop + round(12 * rate)),
            "event_start_loop": loop, "event_end_loop": loop}


def clip_moments(analysis, learning, pid):
    """Use only the persisted selection, never a roster default or a demo."""
    if not three_v_three_eligibility(analysis)["eligible"] or pid is None:
        return []
    if (str(learning.get("selected_player_pid", pid)) != str(pid)
            or not any(str(p["pid"]) == str(pid) for p in analysis["players"])):
        return []
    report = _hard_data_for_player(analysis, pid)
    clock = _clock(analysis["replay"])
    if not report or not clock or _team_facts_error(analysis, pid, report, None):
        return []
    fps, limit = clock
    tracker = analysis["replay"]["tracker_duration_seconds"]
    padding = round(15 * fps)
    moments = {}

    def add(window, label):
        start, end = window.get("start_second"), window.get("end_second")
        if type(start) is int and type(end) is int and 0 <= start <= end <= tracker:
            labels = moments.setdefault((start * 16, end * 16), [])
            if label not in labels:
                labels.append(label)

    opening = learning.get("current_first_five_signals") or {}
    if opening.get("status") == "calculated":
        qualifying = _qualifying_first_five_signals(
            report.get("worker_continuity") or {}, report.get("mineral_exposure") or {},
            report.get("supply_blocks") or {}, report.get("production_utilization") or {},
        )
        for code in opening.get("signals", []):
            for row in qualifying.get(code, []):
                # Opening coaching only supports the portion through 5:00.
                add({**row, "end_second": min(row["end_second"], 300)}, OPENING_LABELS[code])

    review = learning.get("loss_review") or {}
    if review.get("status") != "calculated":
        review = learning.get("postgame_review") or {}
    windows = review.get("windows", [])
    if not windows and learning.get("team_objective", {}).get("domain") in ("composition", "engagement"):
        # Victories can carry a personal loss objective without a defeat report.
        player = next(p for p in analysis["players"] if str(p["pid"]) == str(pid))
        windows, _ = _team_loss_review(analysis, player, tracker, [], {})
    for window in windows:
        add(window, "Personal losses")

    coordination = learning.get("team_coordination") or {}
    if coordination.get("status") == "calculated":
        for window in coordination["windows"]:
            cues = _teamwork({"status": "calculated", "windows": [window]})["teamwork"] or {}
            if "isolated" in cues:
                add(window, "Possible isolation")
            if "split" in cues:
                add(window, "Split fights")
            if "late" in cues:
                add(window, "Attack timing")

    add_reviews(analysis, learning, pid, fps, limit, moments)
    return [
        {"label": " · ".join(labels), "loops_per_second": fps,
         "start_loop": max(0, start - padding), "end_loop": min(limit, end + padding),
         "event_start_loop": start, "event_end_loop": end}
        for (start, end), labels in sorted(moments.items())
    ]
