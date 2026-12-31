"""Score completed independent match audits with one frozen training calibration.

Run from the repository root: python -m scripts.validate_matches TRAIN TEST [TEST ...]
Each folder contains metadata.json and audit.json. Output is JSON on stdout.
"""
import argparse
import json
import math
from pathlib import Path
import re

from scripts.calibrate_battle import score


def _read(folder, *, training=False):
    meta, audit = [json.loads((folder / name).read_text(encoding="utf8"))
                   for name in ("metadata.json", "audit.json")]
    digest = meta["digest"]
    if any(record.get("perspective", "player") != "player" for record in (meta, audit)):
        raise ValueError("Player validation cannot include observer data")
    if not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("Invalid replay digest")
    # Older training captures predate the completion flag and audit digest.
    prefix = training and "complete" not in meta
    if meta.get("failure") or (not prefix and meta.get("complete") is not True):
        raise ValueError("Incomplete replay capture")
    if audit.get("digest", digest if prefix else None) != digest:
        raise ValueError("Audit and capture replay digests do not match")
    if not training and (audit["evaluation"] is not None or audit["excluded_episodes"]
                         or audit["skipped"].get("previously_reviewed", 0)):
        raise ValueError("Use a full independent audit without fitting or exclusions")
    rate, duration = meta["rate"], meta["duration"]
    if rate not in (16, 22.4) or type(duration) is not int or duration <= 0:
        raise ValueError("Invalid capture clock")
    limit = min(duration - math.ceil(6 * rate), meta["last_loop"] if prefix else duration)
    samples = {round(i * 2 * rate) for i in range(1, int(limit / (2 * rate)) + 2)
               if round(i * 2 * rate) <= limit}
    rows = audit["rows"]
    skipped = audit["skipped"]
    if (not samples or max(samples) != meta["last_loop"] or len(samples) != audit["samples"]
            or any(type(v) is not int or v < 0 for v in skipped.values())
            or len(rows) + sum(skipped.values()) != len(samples) or not rows):
        raise ValueError("Missing audit samples or inconsistent capture coverage")
    previous = -math.inf
    for row in rows:
        loop = row["loop"]
        if (type(loop) is not int or loop not in samples or loop - previous < 6 * rate
                or type(row["dead"]) is not bool or row["episode"] in audit["excluded_episodes"]):
            raise ValueError("Invalid, overlapping or excluded observation")
        previous = loop
    return digest, audit


def _scores(rows, prior, risks):
    # Ignore each test audit's local fit and per-row risk, including its local split.
    hold = [int(r["hold"] is not None) for r in rows]
    focused = [int(r["focused"] is not None) for r in rows]
    frozen = [risks.get(str((bool(h), bool(f))), prior) for h, f in zip(hold, focused)]
    return {key: score(rows, predictions) for key, predictions in {
        "calibrated": frozen, "hold": hold, "focused": focused,
        "always_survives": [0] * len(rows), "training_rate": [prior] * len(rows),
    }.items()}


def validate_matches(training, tests):
    digest, source = _read(training, training=True)
    fit = source["evaluation"]
    original = [r for r in source["rows"] if r["episode"] < fit["cutoff"]]
    if (not original or len(original) != fit["training_n"]
            or sum(r["dead"] for r in original) != fit["training_deaths"]):
        raise ValueError("Original training subset does not match its frozen evaluation")
    prior = fit["training_deaths"] / fit["training_n"]
    risks = fit["risks"]
    buckets = {}
    for row in original:
        key = str((row["hold"] is not None, row["focused"] is not None))
        buckets.setdefault(key, []).append(row["dead"])
    expected = {key: (sum(values) + 2 * prior) / (len(values) + 2)
                for key, values in buckets.items()}
    if risks != expected:
        raise ValueError("Invalid frozen risks")
    seen = {digest}
    matches, pooled = [], []
    for folder in tests:
        key, audit = _read(folder)
        if key in seen:
            raise ValueError("Duplicate replay digest across training or test matches")
        seen.add(key)
        rows = audit["rows"]
        pooled.extend(rows)
        matches.append(dict(digest=key, samples=audit["samples"], skipped=audit["skipped"],
                            scores=_scores(rows, prior, risks)))
    if not matches:
        raise ValueError("At least one independent match is required")
    return dict(training=dict(digest=digest, cutoff=fit["cutoff"], n=len(original),
                              deaths=fit["training_deaths"], prior=prior, risks=risks),
                threshold=0.5, matches=matches, pooled=_scores(pooled, prior, risks))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("training", type=Path)
    parser.add_argument("tests", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        print(json.dumps(validate_matches(args.training, args.tests), indent=2, allow_nan=False))
    except (KeyError, OSError, TypeError, ValueError) as exc:
        parser.error(str(exc))
