from __future__ import annotations

from contextlib import nullcontext
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
import ipaddress
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import zlib
from threading import Event, Lock
from secrets import token_hex

import sc2_frame_capture as renderer
import match_video
import play_guard
from play_guard import CapturePaused
from render_queue import QueueError, RenderQueue
from replay_activity import read_replay_member, replay_activity
from replay_clip_moments import clip_moments, lesson_moment

from flask import Blueprint, current_app, jsonify, request

from case_workspace import (
    CaseIntegrityError,
    case_directory,
    legacy_replay,
    load_case_records,
    load_case_summary,
    persist_case_records,
    workspace_root,
)
from replay_intelligence import build_case_learning_index, build_case_learning_summary, team_matchup


master_intel_api = Blueprint("master_intel", __name__, url_prefix="/api/intel")

PACK_SCHEMA_VERSION = "0.1"
MAX_PACK_BYTES = 5 * 1024 * 1024
PACK_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")
VALID_RACES = {"Protoss", "Terran", "Zerg", "Random", "Unknown"}


def _loopback_address(value: str | None) -> bool:
    try:
        return ipaddress.ip_address(str(value or "").split("%", 1)[0]).is_loopback
    except ValueError:
        return str(value or "").lower() == "localhost"


@master_intel_api.before_app_request
def enforce_loopback_browser_authority():
    """Reject DNS-rebinding and cross-origin mutation of the local application."""
    if not _loopback_address(request.remote_addr):
        return jsonify({"ok": False, "error": "The local service accepts loopback requests only."}), 403
    try:
        host = urlsplit(request.host_url).hostname
    except ValueError:
        host = None
    if not _loopback_address(host):
        return jsonify({"ok": False, "error": "The request Host is not a loopback address."}), 403
    fetch_site = str(request.headers.get("Sec-Fetch-Site") or "").lower()
    if fetch_site == "cross-site":
        return jsonify({"ok": False, "error": "Cross-site browser requests are not allowed."}), 403
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        origin = request.headers.get("Origin")
        if origin and origin.rstrip("/").lower() != request.host_url.rstrip("/").lower():
            return jsonify({"ok": False, "error": "Cross-origin local mutations are not allowed."}), 403
    return None


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def app_data_root() -> Path:
    override = os.environ.get("SC2_MASTER_COACH_DATA")
    if override:
        root = Path(override).expanduser()
    elif os.name == "nt":
        root = Path(os.environ.get("APPDATA", Path.home())) / "SC2 Master Coach"
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support" / "SC2 Master Coach"
    else:
        root = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "SC2 Master Coach"
    root.mkdir(parents=True, exist_ok=True)
    return root.resolve()


def player_pack_root() -> Path:
    root = app_data_root() / "PlayerPacks"
    root.mkdir(parents=True, exist_ok=True)
    return root


def bundled_demo_path() -> Path:
    return Path(current_app.static_folder or "static") / "data" / "master-intel-demo-pack.json"


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object.")
    return value


def _atomic_write_json(path: Path, value: dict[str, Any]) -> None:
    """Commit one local JSON record only after its complete payload reaches disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temporary = Path(handle.name)
            json.dump(value, handle, indent=2, ensure_ascii=False)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def _safe_pack_path(pack_id: str) -> Path:
    if not PACK_ID.fullmatch(pack_id):
        raise ValueError("Pack ID must use lowercase letters, numbers, dots, dashes, or underscores.")
    path = (player_pack_root() / f"{pack_id}.json").resolve()
    if player_pack_root() not in path.parents:
        raise ValueError("Pack path escaped local storage.")
    return path


def validate_player_pack(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("Player pack must be a JSON object.")

    pack_id = str(value.get("pack_id") or "").strip().lower()
    if not PACK_ID.fullmatch(pack_id):
        raise ValueError("pack_id is missing or invalid.")

    title = str(value.get("title") or "").strip()
    if not title:
        raise ValueError("title is required.")

    schema_version = str(value.get("schema_version") or "").strip()
    if schema_version not in {PACK_SCHEMA_VERSION, "1.0"}:
        raise ValueError(f"Unsupported player-pack schema: {schema_version or 'missing'}.")

    players = value.get("players")
    if not isinstance(players, list) or not players:
        raise ValueError("players must contain at least one player record.")
    if len(players) > 250:
        raise ValueError("Player pack contains too many player records.")

    normalized_players: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for index, raw in enumerate(players):
        if not isinstance(raw, dict):
            raise ValueError(f"Player record {index + 1} must be an object.")
        player_id = str(raw.get("player_id") or raw.get("id") or "").strip().lower()
        if not PACK_ID.fullmatch(player_id):
            raise ValueError(f"Player record {index + 1} has an invalid player_id.")
        if player_id in seen_ids:
            raise ValueError(f"Duplicate player_id: {player_id}.")
        seen_ids.add(player_id)

        name = str(raw.get("display_name") or raw.get("name") or "").strip()
        if not name:
            raise ValueError(f"Player record {index + 1} is missing display_name.")

        race = str(raw.get("race") or "Unknown").strip().title()
        if race not in VALID_RACES:
            raise ValueError(f"Player {name} has unsupported race {race}.")

        identity = raw.get("identity") if isinstance(raw.get("identity"), dict) else {}
        publisher_declared_verified = bool(
            identity.get("publisher_declared_verified", identity.get("verified", raw.get("verified", False)))
        )
        publisher_declared_confidence = str(
            identity.get("publisher_declared_confidence")
            or identity.get("confidence")
            or raw.get("identity_confidence")
            or ("high" if publisher_declared_verified else "unverified")
        ).strip().lower()
        if publisher_declared_confidence not in {"high", "moderate", "low", "unverified"}:
            publisher_declared_confidence = "unverified"

        coverage = raw.get("coverage") if isinstance(raw.get("coverage"), dict) else {}
        dossier = raw.get("dossier") if isinstance(raw.get("dossier"), dict) else {}
        normalized_players.append(
            {
                "player_id": player_id,
                "display_name": name,
                "race": race,
                "aliases": [str(alias).strip() for alias in raw.get("aliases", []) if str(alias).strip()],
                "identity": {
                    "verified": False,
                    "publisher_declared_verified": publisher_declared_verified,
                    "confidence": "unverified",
                    "publisher_declared_confidence": publisher_declared_confidence,
                    "claim_source": "publisher_declared",
                    "independently_verified": False,
                },
                "coverage": coverage,
                "dossier": dossier,
                "synthetic": bool(value.get("synthetic", False) or raw.get("synthetic", False)),
            }
        )

    return {
        "schema_version": schema_version,
        "pack_id": pack_id,
        "title": title,
        "description": str(value.get("description") or "").strip(),
        "publisher": str(value.get("publisher") or "Unknown local publisher").strip(),
        "pack_version": str(value.get("pack_version") or "1.0.0").strip(),
        "patch_coverage": value.get("patch_coverage") if isinstance(value.get("patch_coverage"), list) else [],
        "synthetic": bool(value.get("synthetic", False)),
        "players": normalized_players,
        "provenance": value.get("provenance") if isinstance(value.get("provenance"), dict) else {},
    }


def store_player_pack(value: dict[str, Any], *, source_filename: str) -> dict[str, Any]:
    normalized = validate_player_pack(value)
    incoming_ids = {row["player_id"] for row in normalized["players"]}
    installed_ids = {
        row["player_id"]
        for pack in load_player_packs()
        if pack.get("pack_id") != normalized["pack_id"]
        for row in pack.get("players") or []
        if isinstance(row, dict) and row.get("player_id")
    }
    collisions = sorted(incoming_ids & installed_ids)
    if collisions:
        raise ValueError(
            "player_id must be unique across installed packs; conflicting ID: "
            + collisions[0]
        )
    payload = json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    normalized["local_import"] = {
        "imported_at": utc_now(),
        "source_filename": source_filename,
        "sha256": sha256(payload).hexdigest(),
    }
    path = _safe_pack_path(normalized["pack_id"])
    _atomic_write_json(path, normalized)
    return pack_summary(normalized)


def pack_summary(pack: dict[str, Any]) -> dict[str, Any]:
    imported = pack.get("local_import") if isinstance(pack.get("local_import"), dict) else {}
    return {
        "pack_id": pack.get("pack_id"),
        "title": pack.get("title"),
        "description": pack.get("description"),
        "publisher": pack.get("publisher"),
        "pack_version": pack.get("pack_version"),
        "patch_coverage": pack.get("patch_coverage") or [],
        "synthetic": bool(pack.get("synthetic")),
        "player_count": len(pack.get("players") or []),
        "imported_at": imported.get("imported_at"),
        "integrity_sha256": imported.get("sha256"),
    }


def load_player_packs() -> list[dict[str, Any]]:
    packs: list[dict[str, Any]] = []
    for path in sorted(player_pack_root().glob("*.json")):
        try:
            stored = _read_json(path)
            imported = stored.get("local_import") if isinstance(stored.get("local_import"), dict) else {}
            claimed_digest = str(imported.get("sha256") or "")
            unsigned = {key: value for key, value in stored.items() if key != "local_import"}
            normalized = validate_player_pack(unsigned)
            payload = json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            if not claimed_digest or sha256(payload).hexdigest() != claimed_digest:
                continue
            normalized["local_import"] = imported
            packs.append(normalized)
        except (OSError, ValueError, json.JSONDecodeError):
            continue
    return packs


def flatten_players() -> list[dict[str, Any]]:
    players: list[dict[str, Any]] = []
    for pack in load_player_packs():
        summary = pack_summary(pack)
        for row in pack.get("players") or []:
            if not isinstance(row, dict):
                continue
            identity = row.get("identity") if isinstance(row.get("identity"), dict) else {}
            publisher_claim = bool(
                identity.get("publisher_declared_verified", identity.get("verified", False))
            ) and not bool(identity.get("independently_verified", False))
            players.append(
                {
                    **row,
                    "pack_id": summary["pack_id"],
                    "pack_title": summary["title"],
                    "pack_version": summary["pack_version"],
                    "pack_synthetic": summary["synthetic"],
                    "patch_coverage": summary["patch_coverage"],
                    "identity_label": "Publisher-declared" if publisher_claim else "Unverified",
                    "identity_trust": "publisher_declared" if publisher_claim else "unverified",
                    "identity_confidence": identity.get("confidence", "unverified"),
                    "publisher_declared_confidence": identity.get("publisher_declared_confidence", "unverified"),
                }
            )
    players.sort(key=lambda row: (str(row.get("display_name") or "").lower(), str(row.get("pack_title") or "").lower()))
    return players


def _present_team_case(manifest: dict, analysis: dict) -> None:
    """Correct legacy duel labels in validated response copies only."""
    matchup = team_matchup(analysis)
    if not matchup:
        return
    label = f"{manifest.get('map') or 'Replay'} {matchup}"
    manifest.update(matchup=matchup, display_name=label)
    if analysis.get("case"):
        analysis["case"].update(matchup=matchup, display_name=label)
    for player in analysis.get("analysis_by_player", {}).values():
        player["matchup"] = matchup
        envelope = (player.get("hard_data") or {}).get("fact_envelope") or {}
        for key in ("player", "compatibility_fingerprint"):
            if isinstance(envelope.get(key), dict):
                envelope[key]["matchup"] = matchup
        # Cached narratives and scores may have treated an ally as the opponent.
        for key in ("strategy_narrative", "doctrine", "violations", "score"):
            player.pop(key, None)


def list_recent_cases(limit: int = 20, *, with_history: bool = False) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    root = workspace_root()
    for path in root.iterdir():
        if not path.is_dir():
            continue
        try:
            selection = _case_player_selection(path.name)
            summary = load_case_summary(path.name, selection["selected_player_pid"] if selection else None)
            value = summary["manifest"]
            value.pop("_history", None)
            if summary["lineup"]:
                label = f"{value.get('map') or 'Replay'} {summary['lineup']}"
                value.update(matchup=summary["lineup"], display_name=label)
        except (OSError, ValueError, CaseIntegrityError):
            # Preserve recovery discoverability without trusting any failed metadata.
            # The directory name is already a bounded local case identifier; no
            # replay-derived labels, players, patch, or matchup escape this branch.
            if re.fullmatch(r"[a-f0-9]{12,64}", path.name) and (
                path / "replay.SC2Replay"
            ).is_file():
                rows.append({
                    "case_id": path.name,
                    "display_name": "Replay needs re-import",
                    "analysis_available": False,
                    "integrity_status": "failed",
                    "recovery_required": True,
                    "recovery_action": "reimport_original_replay",
                    "imported_at": None,
                    "created_at": None,
                    "patch": None,
                    "matchup": None,
                    "map": None,
                })
            continue
        value["case_id"] = value.get("case_id") or path.name
        value["analysis_available"] = True
        value["integrity_status"] = "verified_local"
        value["recovery_required"] = False
        value["imported_at"] = value.get("created_at")
        value["source_evidence_class"] = summary["source"]
        played = _played_at(summary["played_at"])
        if summary["lineup"] and summary["source"] == "observed_replay":
            value["team_played_at"] = played.isoformat() if played else None
        if with_history and played and summary["history"]:
            value["_history"] = (bool(summary["lineup"]), played, {
                **summary["history"], "case_id": path.name,
                "played_at": played.isoformat().replace("+00:00", "Z"),
            })
        rows.append(value)
    rows.sort(key=lambda row: str(row.get("created_at") or ""), reverse=True)
    return rows[: max(1, min(limit, 100))]


def _case_player_selection(case_id: str) -> dict[str, Any] | None:
    try:
        value = _read_json(case_directory(case_id) / "player-selection.json")
    except (FileNotFoundError, ValueError, OSError, json.JSONDecodeError):
        return None
    pid = str(value.get("selected_player_pid") or "").strip()
    return value if (
        value.get("schema_version") == "1.0"
        and value.get("case_id") == case_id
        and value.get("authority") == "player_report"
        and pid
    ) else None


def _played_at(value: Any) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def load_learning_indexes(
    *, exclude_case_id: str | None = None, before_played_at: Any = None, team: bool = False
) -> list[dict[str, Any]]:
    """Load only fingerprints whose local replay ownership was explicitly reported."""
    target_played_at = _played_at(before_played_at)
    if target_played_at is None:
        return []
    return [row for is_team, when, row in _selected_history()
            if is_team == team and when < target_played_at and row["case_id"] != exclude_case_id]


def _selected_history(cases=None):
    """Reuse verified projections for this request, without re-reading every case."""
    if cases is None:
        cases = list_recent_cases(100, with_history=True)
    return [row["_history"] for row in cases if row.get("_history")]


def latest_data_timestamp(recent=None, packs=None) -> str | None:
    if recent is None:
        recent = list_recent_cases(100)
    timestamps = [str(row.get("created_at") or "") for row in recent]
    for pack in packs if packs is not None else load_player_packs():
        imported = pack.get("local_import") if isinstance(pack.get("local_import"), dict) else {}
        timestamps.append(str(imported.get("imported_at") or ""))
    rows = sorted((value for value in timestamps if value), reverse=True)
    return rows[0] if rows else None


@master_intel_api.get("/status")
def status():
    recent = list_recent_cases(100)
    packs = load_player_packs()
    return jsonify(
        {
            "ok": True,
            "version": current_app.config.get("APP_VERSION", "unknown"),
            "offline_only": bool(current_app.config.get("OFFLINE_ONLY", True)),
            "network_required": False,
            "automatic_updates": False,
            "connect_policy": "self_only",
            "workspace": str(workspace_root()),
            "data_root": str(app_data_root()),
            "replay_count": len(recent),
            "pack_count": len(packs),
            "player_count": len(flatten_players()),
            "latest_local_data": latest_data_timestamp(recent, packs),
        }
    )


def _platform_label() -> str:
    if os.name == "nt":
        return "Windows"
    if sys.platform == "darwin":
        return "macOS"
    return "Linux"


def _optional_readiness() -> dict[str, dict[str, Any]]:
    optional: dict[str, dict[str, Any]] = {}
    try:
        from sc2_frame_capture import capture_status

        capture = capture_status()
        optional["frame_capture"] = {
            "status": "ready" if capture.get("available") else "unavailable",
            "manual_fallback": True,
        }
    except Exception:
        optional["frame_capture"] = {"status": "unavailable", "manual_fallback": True}
    try:
        from python_strategy_science.storage import database_health

        science = database_health()
        optional["strategy_science"] = {
            "status": "ready" if science.get("ok") else "unavailable",
            "state_authority": "strategic_os",
            "manual_fallback": True,
        }
    except Exception:
        optional["strategy_science"] = {
            "status": "unavailable", "state_authority": "strategic_os", "manual_fallback": True
        }
    try:
        from python_strategy_science.voice import voice_status

        voice = voice_status()
        optional["voice"] = {
            "status": "ready" if voice.get("ok") else "unavailable",
            "offline": True,
            "manual_fallback": True,
        }
    except Exception:
        optional["voice"] = {"status": "unavailable", "offline": True, "manual_fallback": True}
    return optional


def _storage_write_status(root: Path) -> str:
    temporary: Path | None = None
    try:
        root.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=root, prefix=".sc2mc-write-probe-", delete=False
        ) as handle:
            temporary = Path(handle.name)
            handle.write(b"local-storage-probe")
            handle.flush()
            os.fsync(handle.fileno())
        temporary.unlink()
        temporary = None
        return "ready"
    except OSError:
        return "unavailable"
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


@master_intel_api.get("/support-report")
def support_report():
    """Return an allowlisted diagnostic summary without local paths or player data."""
    try:
        recent = list_recent_cases(100)
        packs = load_player_packs()
        players = flatten_players()
        replay_storage_status = _storage_write_status(workspace_root())
        player_library_status = _storage_write_status(player_pack_root())
        parser_ready = True
        try:
            import sc2reader  # noqa: F401
        except Exception:
            parser_ready = False
        return jsonify(
            {
                "schema_version": "1.0",
                "generated_at": utc_now(),
                "application": {
                    "version": current_app.config.get("APP_VERSION", "unknown"),
                    "platform": _platform_label(),
                    "offline_only": bool(current_app.config.get("OFFLINE_ONLY", True)),
                },
                "core": {
                    "local_service": "ready",
                    "replay_parser": "ready" if parser_ready else "unavailable",
                    "replay_storage": {"status": replay_storage_status, "case_count": len(recent)},
                    "player_library": {
                        "status": player_library_status, "pack_count": len(packs), "player_count": len(players)
                    },
                },
                "optional": _optional_readiness(),
                "privacy": {
                    "filesystem_paths_included": False,
                    "replay_or_player_identity_included": False,
                    "raw_audio_included": False,
                },
            }
        )
    except Exception:
        return jsonify({"ok": False, "error": "The local support report could not be generated."}), 503


@master_intel_api.post("/storage/open")
def open_storage():
    payload = request.get_json(silent=True) or {}
    target = payload.get("target")
    roots = {"replays": workspace_root, "application": app_data_root}
    if target not in roots:
        return jsonify({"ok": False, "error": "Choose the replay or application data folder."}), 400
    try:
        directory = roots[target]().resolve()
        if os.name == "nt":
            os.startfile(str(directory))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(directory)])
        else:
            subprocess.Popen(["xdg-open", str(directory)])
        return jsonify({"ok": True, "target": target})
    except Exception:
        return jsonify(
            {"ok": False, "error": "The folder could not be opened. Copy its path from Settings instead."}
        ), 422


@master_intel_api.get("/recent")
def recent():
    try:
        limit = int(request.args.get("limit", "12"))
    except ValueError:
        limit = 12
    games = list_recent_cases(limit)
    for game in games:
        if game.get("team_played_at"):
            game["team_player_selected"] = bool(_case_player_selection(game["case_id"]))
    return jsonify({"ok": True, "games": games})


_queue_lock = Lock()


def _run_video(item, report):
    payload = {"player_pid": item["player_pid"]}
    run = _render_match if item["kind"] == "match" else _render_clip
    reply = current_app.make_response(run(item["case_id"], item["key"], payload, report))
    body = reply.get_json()
    if reply.status_code == 200 and body.get("ok"):
        return
    message = body.get("error") or "Could not prepare this video."
    if body.get("code") in ("render_paused", "game_open"):
        raise CapturePaused(message)
    raise QueueError(message)


def _video_queue():
    app = current_app._get_current_object()
    root = app_data_root()

    def run(item, report):
        with app.app_context():
            if app_data_root() != root:
                raise QueueError("Local profile changed. Reopen Coach.")
            _run_video(item, report)

    with _queue_lock:
        queue = app.extensions.get("sc2_video")
        if queue is None or queue.path.parent != root:
            queue = app.extensions["sc2_video"] = RenderQueue(root, run)
        return queue


def resume_pending_renders(app):
    """The desktop already owns the exclusive port. Nothing runs outside Coach."""
    with app.app_context():
        try:
            _video_queue().resume()
        except (OSError, QueueError):
            app.logger.warning("Saved video requests could not be read.")


def _submit_video(kind, case_id, pid, key):
    try:
        job = _video_queue().submit(kind, case_id, pid, key)
        return jsonify(ok=True, queued=True, job=job), 202
    except (OSError, QueueError) as exc:
        return jsonify(error=str(exc) if isinstance(exc, QueueError) else "Could not save the local video request."), 503


@master_intel_api.get("/video-jobs")
def video_jobs():
    try:
        return jsonify(ok=True, jobs=_video_queue().snapshot())
    except (OSError, QueueError):
        return jsonify(error="Saved video requests unavailable. Check your local profile."), 503


@master_intel_api.post("/video-jobs/<job_id>/cancel")
def cancel_video_job(job_id):
    try:
        if re.fullmatch("[a-f0-9]{32}", job_id) and _video_queue().cancel(job_id):
            return jsonify(ok=True)
        return jsonify(error="This recording is no longer queued."), 409
    except (OSError, QueueError):
        return jsonify(error="The request could not be stopped. Check local storage."), 503


def _lesson_complete(target, lesson, pid):
    """Check a local short lesson before offering playback or scheduling repair."""
    try:
        index = target / "clip.json"
        if (index.resolve() != index or not index.is_file() or index.stat().st_size > 4 * 1024**2):
            return False
        info = _read_json(index)
        loops = info["loops"]
        if not (info.get("actual_game_render") is True and not info.get("observer_only")
                and str(info.get("player_id")) == pid and info.get("fps") == 8
                and info.get("width") == 1280 and info.get("height") == 360
                and info.get("loops_per_second") == lesson["loops_per_second"]
                and isinstance(loops, list) and 2 <= len(loops) <= 200
                and all(type(loop) is int for loop in loops)
                and lesson["start_loop"] <= loops[0] <= lesson["event_start_loop"]
                and lesson["event_end_loop"] <= loops[-1] <= lesson["end_loop"]
                and all(0 < b-a <= 3 for a, b in zip(loops,loops[1:]))):
            return False
        with os.scandir(target) as listing:
            present = {entry.name for entry in listing if entry.is_file(follow_symlinks=False)
                       and 0 < entry.stat(follow_symlinks=False).st_size <= match_video.MAX_PAIR}
        return all(f"{index:06}.jpg" in present for index in range(len(loops)))
    except (ValueError, KeyError, OSError, TypeError):
        return False


def _publish_lesson(out, target, lesson, pid):
    if not _lesson_complete(out, lesson, pid):
        raise renderer.CaptureUnavailable("Incomplete synchronized coverage.")
    if not target.exists():
        out.rename(target)
        return
    if not target.is_dir() or target.resolve() != target:
        raise renderer.CaptureUnavailable("Invalid local clip directory.")
    if _lesson_complete(target, lesson, pid):
        return
    # Only replace a broken cache after its replacement passed validation.
    previous = target.with_name("incomplete-" + token_hex(16))
    target.rename(previous)
    try:
        out.rename(target)
    except OSError:
        if not target.exists():
            previous.rename(target)
        raise


def _map_missing(replay):
    """A missing standard cache entry is a hint. Explicit retry can use another install."""
    if os.name != "nt" or not replay or not os.environ.get("PROGRAMDATA"):
        return False
    try:
        import sc2reader
        root = Path(os.environ["PROGRAMDATA"]) / "Blizzard Entertainment" / "Battle.net" / "Cache"
        if not root.is_dir():
            return False
        key = sc2reader.load_replay(BytesIO(replay), load_level=1, load_map=False).map_hash
        if not isinstance(key, str) or not re.fullmatch("[0-9a-f]{64}", key):
            return False
        return not (root / key[:2] / key[2:4] / (key + ".s2ma")).is_file()
    except Exception:
        return False  # Never withhold based on an unreadable hint.


def _video_info(case_id, analysis, history):
    """Bound the home list to facts. Preparing or playing still rechecks the case."""
    pid = str((_case_player_selection(case_id) or {}).get("selected_player_pid") or "")
    if pid not in (analysis.get("analysis_by_player") or {}):
        return {"state": "choose"}
    before = _played_at(analysis.get("replay", {}).get("date"))
    team = bool(team_matchup(analysis))
    earlier = [row for is_team, when, row in history if is_team == team and before and
               when < before and row["case_id"] != case_id]
    learning = build_case_learning_summary(analysis, earlier, target_player_pid=pid)
    lesson = lesson_moment(analysis, learning, pid)
    if not lesson:
        return {"state": "report"}
    _bind_clip(lesson, analysis, pid, lesson=True)
    key = lesson["key"]
    clip = case_directory(case_id) / "frames" / ("clip-" + key)
    state = "missing"
    if clip.exists():
        state = "saved" if _lesson_complete(clip, lesson, pid) else "incomplete"
    elif _map_missing(_case_replay_bytes(case_id,analysis)):
        state = "map"
    match = match_video.plan(analysis, pid, lesson)
    return {"state": state, "player_pid": pid, "key": key, "match_key": match and match["key"],
            "match_recorded": bool(match and (app_data_root() / ("match-" + match["key"] + ".sha256")).is_file())}


@master_intel_api.get("/video-library")
def video_library():
    cases = list_recent_cases(100, with_history=True)
    history = _selected_history(cases)
    games = []
    for case in cases:
        case_id = case["case_id"]
        if case.get("source_evidence_class") != "observed_replay" and not case.get("recovery_required"):
            continue
        try:
            if case.get("recovery_required"):
                legacy_replay(case_id, current_app.config.get("MAX_CONTENT_LENGTH") or 40 * 1024**2)
                info = {"state": "legacy"}
            elif not _case_player_selection(case_id):
                info = {"state": "choose"}
            else:
                _, analysis, _ = load_case_records(case_id)
                _present_team_case(case, analysis)
                info = _video_info(case_id, analysis, history)
                if analysis.get("replay",{}).get("type") == "FFA":
                    info["matchup"] = "FFA"
        except (ValueError, KeyError, TypeError, OSError, CaseIntegrityError):
            info = {"state": "repair"}
        games.append({"case_id": case_id, "map": case.get("map"), "matchup": case.get("matchup"),
                      "imported_at": case.get("imported_at"), "duration": case.get("duration"), **info})
    return jsonify(ok=True, games=games)


_clip_lock = Lock()
_CLIP_CACHE_VERSION = 7  # Include local counterfactual battles.


def _bind_clip(moment, analysis, pid, *, lesson=False):
    identity = [_CLIP_CACHE_VERSION, analysis["source"]["digest_sha256"], str(pid),
                moment["start_loop"], moment["end_loop"], moment["loops_per_second"]]
    if lesson:
        identity.extend(["lesson", moment["event_start_loop"]])
    moment["key"] = sha256(json.dumps(identity).encode()).hexdigest()[:32]


def _clip_plan(analysis, learning, pid):
    moments = clip_moments(analysis, learning, pid)
    for moment in moments:
        _bind_clip(moment, analysis, pid)
    return moments


def _game_open():
    """Do not start a second game for automatic rendering during a match."""
    if os.name != "nt":
        return False
    try:
        result = subprocess.run(
            [str(Path(os.environ["SystemRoot"]) / "System32" / "tasklist.exe"),
             "/FI", "IMAGENAME eq SC2*", "/FO", "CSV", "/NH"],
            stdout=subprocess.PIPE, timeout=6, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        return result.returncode != 0 or any(name in result.stdout.lower()
                                             for name in (b'"sc2_x64.exe"', b'"sc2.exe"'))
    except (OSError, subprocess.TimeoutExpired, KeyError):
        return True


def _source_stamp(case_id):
    case = case_directory(case_id)
    result = []
    for name in ("replay.SC2Replay", "manifest.json", "analysis.json", "learning-index.json"):
        path = case / name
        if path.resolve() != path:
            raise CaseIntegrityError("Unexpected case path.")
        info = path.stat()
        result.append((info.st_size, info.st_ino, info.st_mtime_ns, info.st_ctime_ns))
    return tuple(result)


def _check_source(case_id, data):
    """Do not pair newly recorded footage with a replaced replay or report."""
    try:
        stamp = _source_stamp(case_id)
        manifest, _, _ = load_case_records(case_id)
        if (manifest.get("metadata_revision") == data["manifest"].get("metadata_revision")
                and manifest.get("digest_sha256") == data["analysis"]["source"]["digest_sha256"]
                and stamp == _source_stamp(case_id)
                and str((_case_player_selection(case_id) or {}).get("selected_player_pid")) == data["selected_player_pid"]):
            return stamp
    except (OSError, ValueError, CaseIntegrityError):
        pass
    raise match_video.MatchUnavailable("Replay or player changed. Reopen Video.")


@master_intel_api.post("/cases/<case_id>/clips/<key>")
def render_clip(case_id, key):
    return _render_clip(case_id, key, request.get_json(silent=True))


def _render_clip(case_id, key, payload, report=None):
    """Only render a server-selected window from an integrity-checked local case."""
    if not isinstance(payload, dict) or not re.fullmatch(r"[0-9a-f]{32}", key):
        return jsonify(error="Invalid clip request."), 400
    detail = case_detail(case_id)
    if isinstance(detail, tuple):
        return detail
    data = detail.get_json()
    pid = data["selected_player_pid"]
    if not pid or str(payload.get("player_pid")) != pid:
        return jsonify(error="Player selection changed. Reopen this replay."), 409
    moment = next((m for m in data["learning"].get("clip_moments", []) if m["key"] == key), None)
    lesson = data["learning"].get("lesson_moment")
    if lesson and lesson["key"] == key:
        moment = lesson
    if not moment:
        return jsonify(error="This clip is no longer in the report."), 404
    case = case_directory(case_id)
    frames = case / "frames"
    target = frames / ("clip-" + key)
    if frames.resolve() != frames or target.resolve() != target:
        return jsonify(error="Invalid local clip directory."), 409
    start, end = moment["start_loop"], moment["end_loop"]
    rate = moment["loops_per_second"]
    cached = target.exists() and (moment is not lesson or _lesson_complete(target, lesson, pid))
    if not cached and payload.get("saved_only") is True:
        return jsonify(error="This lesson is no longer saved. Retry footage."), 409
    if not cached and moment is lesson and payload.get("background") is True:
        return _submit_video("lesson", case_id, pid, key)
    with nullcontext() if cached else _clip_lock:
        try:
            if str((_case_player_selection(case_id) or {}).get("selected_player_pid")) != pid:
                return jsonify(error="Player selection changed. Reopen this replay."), 409
            if not target.exists() or (moment is lesson and not cached and not _lesson_complete(target, lesson, pid)):
                if cached:
                    return jsonify(error="This saved lesson is no longer available."), 409
                if moment is lesson and _game_open():
                    return jsonify(error="Rendering paused for gameplay. Close StarCraft II when you finish playing.",
                                   code="game_open"), 503
                if report:
                    report("lesson")
                frames.mkdir(exist_ok=True)
                with tempfile.TemporaryDirectory(dir=case) as work:
                    out = Path(work) / "render"
                    out.mkdir()
                    req = renderer.CaptureRequest(case / "replay.SC2Replay", out, start / rate,
                                                  int(pid), width=640, height=360, moment_key=key,
                                                  expected_digest=data["analysis"]["source"]["digest_sha256"])
                    if "sustained gap" in moment["label"]:
                        result = renderer.capture_gap_clip(req, start_loop=start, end_loop=end,
                                                           loops_per_second=rate)
                    else:
                        result = renderer.capture_replay_clip(req, start_loop=start, end_loop=end,
                                                          fps=8, loops_per_second=rate)
                    loops = result["loops"]
                    if (len(loops) < 2 or loops[0] > moment["event_start_loop"]
                            or loops[-1] < moment["event_end_loop"]
                            or not all(start <= a < b <= end for a,b in zip(loops, loops[1:]))
                            or not all((out / f"{i:06}.jpg").is_file() for i in range(len(loops)))):
                        raise renderer.CaptureUnavailable("Incomplete synchronized coverage.")
                    if str((_case_player_selection(case_id) or {}).get("selected_player_pid")) != pid:
                        return jsonify(error="Player selection changed during capture."), 409
                    (out / "clip.json").write_text(json.dumps(result), encoding="utf8")
                    _check_source(case_id, data)
                    play_guard.saving()
                    if moment is lesson:
                        _publish_lesson(out, target, lesson, pid)
                    else:
                        out.rename(target)
            result = json.loads((target / "clip.json").read_text(encoding="utf8"))
            if not all((target / f"{i:06}.jpg").is_file() for i in range(len(result["loops"]))):
                return jsonify(error="Local clip is incomplete. Restore the missing frames before playback."), 422
            return jsonify(ok=True, **result, base_url=f"/api/cases/{case_id}/frames/clip-{key}/")
        except match_video.MatchUnavailable as exc:
            return jsonify(error=str(exc)), 409
        except CapturePaused as exc:
            return jsonify(error=str(exc), code="render_paused"), 503
        except renderer.MissingReplayMap:
            return jsonify(error=renderer.MAP_MESSAGE, code="missing_map"), 503
        except renderer.MissingReplayBuild as exc:
            return jsonify(error=exc.help_text, code="missing_build"), 503
        except renderer.CaptureUnavailable:
            return jsonify(error="SC2 could not render both views. Check the local replay build, map and recorded camera."), 503
        except Exception:
            current_app.logger.exception("Local replay clip failed")
            return jsonify(error="Clip capture failed. Check the replay and available disk space."), 422


# The short lesson stays available while a longer rendering is in progress.
# Only the current process can authorize playback of an integrity-checked pair.
_match_lock = Lock()
_match_status = {}
_match_access = {}
_access_lock = Lock()
_match_waits = {}
_wait_lock = Lock()


@master_intel_api.get("/cases/<case_id>/matches/<key>")
def match_status(case_id, key):
    return jsonify(_match_status.get((case_id, key), {"phase": "idle"}))


@master_intel_api.post("/cases/<case_id>/matches/<key>/cancel-wait")
def cancel_match_wait(case_id, key):
    payload = request.get_json(silent=True)
    with _wait_lock:
        pending = _match_waits.get((case_id, key))
        if not pending or not isinstance(payload, dict) or payload.get("wait_id") != pending[0]:
            return jsonify(error="This wait has ended."), 409
        pending[1].set()
    return jsonify(ok=True)


def _wait_for_match(slot, reason):
    # One request owns the existing match lock. Do not hold an SC2 process,
    # the engine lock, or an open staging context during the wait.
    wait_id, cancel = token_hex(16), Event()

    def paused(message):
        _match_status[slot] = dict(phase="paused", reason=message, wait_id=wait_id,
                                   resumable=match_video.can_resume(slot[1]))

    with _wait_lock:
        _match_waits[slot] = (wait_id, cancel)
    try:
        paused(reason)
        ready = play_guard.wait_for_clear(cancel, paused)
    finally:
        with _wait_lock:
            _match_waits.pop(slot, None)
    return ready and not cancel.is_set()


@master_intel_api.get("/cases/<case_id>/matches/<key>/frames/<name>")
def match_frame(case_id, key, name):
    access = _match_access.get((case_id, key))
    if not access or not re.fullmatch(r"[0-9]{6}\.jpg", name):
        return "", 404
    pid, hashes, stamp = access
    try:
        if _source_stamp(case_id) != stamp:
            return "", 409
    except (ValueError, OSError):
        return "", 409
    if str((_case_player_selection(case_id) or {}).get("selected_player_pid")) != pid:
        return "", 409
    try:
        path = match_video.folder(app_data_root()) / key
        content = match_video.frame(path, int(name[:6]), hashes)
    except (OSError, ValueError, match_video.MatchUnavailable):
        return "", 404
    return content, 200, {"Content-Type": "image/jpeg", "Cache-Control": "private, no-store",
                          "X-Content-Type-Options": "nosniff"}


@master_intel_api.post("/cases/<case_id>/matches/<key>")
def render_match(case_id, key):
    return _render_match(case_id, key, request.get_json(silent=True))


def _render_match(case_id, key, payload, report=None):
    if not isinstance(payload, dict) or not re.fullmatch(r"[0-9a-f]{32}", key):
        return jsonify(error="Invalid match request."), 400
    detail = case_detail(case_id)
    if isinstance(detail, tuple):
        return detail
    data = detail.get_json()
    pid = data["selected_player_pid"]
    spec = data["learning"].get("full_match")
    if not pid or str(payload.get("player_pid")) != pid or not spec or spec["key"] != key:
        return jsonify(error="The replay or player changed. Reopen Video."), 409
    slot = (case_id, key)
    root = app_data_root()

    def selected():
        return str((_case_player_selection(case_id) or {}).get("selected_player_pid")) == pid

    def respond(result, hashes):
        if not selected():
            return jsonify(error="Player changed. Reopen Video."), 409
        try:
            stamp = _check_source(case_id, data)
        except match_video.MatchUnavailable as exc:
            return jsonify(error=str(exc)), 409
        with _access_lock:
            if slot not in _match_access and len(_match_access) >= 4:
                _match_access.pop(next(iter(_match_access)))
            _match_access[slot] = (pid, hashes, stamp)
        return jsonify(ok=True, **result, base_url=f"/api/intel/cases/{case_id}/matches/{key}/frames/")

    if payload.get("saved_only") is True or payload.get("background") is True:
        try:
            saved = match_video.saved(root, spec, pid)
        except match_video.MatchUnavailable as exc:
            return jsonify(error=str(exc)), 409
        except (OSError, ValueError):
            return jsonify(error="Reconnect D: to load this saved match."), 409
        if saved:
            return respond(*saved)
        if payload.get("saved_only") is True:
            return jsonify(error="The full match is missing from D:. Prepare it again."), 409
        return _submit_video("match", case_id, pid, key)
    if not _match_lock.acquire(blocking=False):
        return jsonify(error="Another match is preparing. Try again when it finishes."), 409
    try:

        def progress(phase, completed, total):
            if completed % 32 == 0:
                match_video.check_space(match_video.folder(root))
                if not selected():
                    raise match_video.MatchUnavailable("Player changed. Reopen Video.")
            _match_status[slot] = dict(phase=phase, completed=completed, total=total)
            if report:
                report(phase, completed=completed, total=total)

        def render(out, checkpoint):
            if _game_open():
                raise CapturePaused("Rendering paused. Close StarCraft II when you finish playing.")
            req = renderer.CaptureRequest(case_directory(case_id) / "replay.SC2Replay", out,
                                          0, int(pid), width=640, height=360, moment_key=key,
                                          expected_digest=data["analysis"]["source"]["digest_sha256"])
            result = renderer.capture_full_match(
                req, duration_seconds=spec["duration_seconds"], fps=spec["fps"],
                loops_per_second=spec["loops_per_second"], progress=progress, checkpoint=checkpoint)
            if not selected():
                raise match_video.MatchUnavailable("Player changed. Reopen Video.")
            return result

        while True:
            _match_status[slot] = {"phase": "starting"}
            try:
                result, hashes = match_video.prepare(root, spec, pid, render,
                                                     before_publish=lambda: _check_source(case_id, data))
                break
            except CapturePaused as exc:
                if payload.get("auto_resume") is not True or os.name != "nt":
                    raise
                if not _wait_for_match(slot, str(exc)):
                    return jsonify(error="Auto-resume stopped. Select Full match to continue.",
                                   code="wait_cancelled"), 409
                # Never trust a stale player or replay after a long pause.
                latest = case_detail(case_id)
                if isinstance(latest, tuple):
                    return latest
                if not selected() or latest.get_json()["learning"].get("full_match") != spec:
                    return jsonify(error="The replay or player changed. Reopen Video."), 409
        return respond(result, hashes)
    except CapturePaused as exc:
        return jsonify(error=str(exc), code="render_paused", resumable=match_video.can_resume(key)), 503
    except match_video.MatchUnavailable as exc:
        return jsonify(error=str(exc)), 409
    except renderer.MissingReplayMap:
        return jsonify(error=renderer.MAP_MESSAGE, code="missing_map"), 503
    except renderer.MissingReplayBuild as exc:
        return jsonify(error=exc.help_text, code="missing_build"), 503
    except renderer.CaptureUnavailable:
        return jsonify(error="SC2 could not render this whole match. Check the replay build and map."), 503
    except Exception:
        current_app.logger.exception("Local match capture failed")
        return jsonify(error="Check D: and the local SC2 installation, then try Full match again."), 422
    finally:
        _match_status.pop(slot, None)
        _match_lock.release()


_METADATA_LIMIT = 64 * 1024


class _ReplayMetadataStream(BytesIO):
    """Limit MPQ header and table reads as well as the metadata member."""

    def read(self, size=-1):
        if not 0 <= size <= _METADATA_LIMIT:
            raise ValueError("Unsupported MPQ metadata size.")
        return super().read(size)


def _game_metadata(replay: bytes) -> dict:
    import mpyq  # Included with the local SC2 replay reader.

    archive = mpyq.MPQArchive(_ReplayMetadataStream(replay), listfile=False)
    data = read_replay_member(archive, "replay.gamemetadata.json", _METADATA_LIMIT)
    if not data:
        return {}
    value = json.loads(data.decode("utf-8-sig"))
    return value if isinstance(value, dict) else {}


def _case_replay_bytes(case_id: str, analysis: dict) -> bytes | None:
    """Use one size- and digest-checked copy for both optional measurements."""
    source = analysis.get("source") or {}
    if source.get("evidence_class") != "observed_replay":
        return None
    try:
        path = case_directory(case_id) / "replay.SC2Replay"
        if path.resolve() != path or not path.is_file():
            return None
        limit = current_app.config.get("MAX_CONTENT_LENGTH") or 40 * 1024 * 1024
        with path.open("rb") as stream:
            size = os.fstat(stream.fileno()).st_size
            if not 0 < size <= limit:
                return None
            replay = stream.read(size + 1)
        if len(replay) != size or sha256(replay).hexdigest() != source.get("digest_sha256"):
            return None
        return replay
    except (OSError, ValueError):
        return None


def _case_match_apm(replay: bytes | None, analysis: dict) -> dict[str, float]:
    """SC2's match averages, never a clip rate or a camera/command estimate."""
    if not replay:
        return {}
    try:
        players = _game_metadata(replay).get("Players")
    except (ImportError, OSError, ValueError, IndexError, struct.error, zlib.error, RecursionError):
        # Old or unsupported game metadata must never take down replay review.
        return {}
    if not isinstance(players, list):
        return {}
    roster = {str(p.get("pid")): p.get("race") for p in analysis.get("players", [])
              if isinstance(p, dict)}
    by_pid = {}
    seen = set()
    for player in players:
        if not isinstance(player, dict) or type(player.get("PlayerID")) is not int:
            continue
        pid = str(player["PlayerID"])
        if pid in seen:
            by_pid.pop(pid, None)
            continue
        seen.add(pid)
        if pid not in roster or pid not in (analysis.get("analysis_by_player") or {}):
            continue
        if player.get("AssignedRace") and player["AssignedRace"] != str(roster[pid])[:4]:
            continue
        apm = player.get("APM")
        if type(apm) in (int, float) and 0 <= apm <= sys.float_info.max:
            by_pid[pid] = apm
    return by_pid


@master_intel_api.get("/cases/<case_id>")
def case_detail(case_id: str):
    try:
        manifest, analysis, _learning_index = load_case_records(case_id)
    except CaseIntegrityError:
        return jsonify({
            "ok": False,
            "error": "Replay case integrity check failed. Re-import the original replay to repair it.",
        }), 409
    except (FileNotFoundError, ValueError, OSError, json.JSONDecodeError):
        return jsonify({"ok": False, "error": "Replay analysis was not found."}), 404
    _present_team_case(manifest, analysis)
    stored_selection = _case_player_selection(case_id)
    selected_player_pid = str((stored_selection or {}).get("selected_player_pid") or "")
    analyses = analysis.get("analysis_by_player") or {}
    selection_recovery_required = bool(selected_player_pid and selected_player_pid not in analyses)
    if selected_player_pid and selected_player_pid not in analyses:
        selected_player_pid = ""
    if selected_player_pid:
        learning = build_case_learning_summary(
            analysis,
            load_learning_indexes(
                team=bool(team_matchup(analysis)),
                exclude_case_id=case_id,
                before_played_at=(analysis.get("replay") or {}).get("date"),
            ),
            target_player_pid=selected_player_pid,
        )
    else:
        learning = {
            "status": "withheld",
            "reason": "Choose which replay player is you before personal coaching is calculated.",
            "requires_player_selection": True,
        }
    if selected_player_pid and team_matchup(analysis):
        learning["clip_moments"] = _clip_plan(analysis, learning, selected_player_pid)
    if selected_player_pid:
        lesson = lesson_moment(analysis, learning, selected_player_pid)
        if lesson:
            _bind_clip(lesson, analysis, selected_player_pid, lesson=True)
            learning["lesson_moment"] = lesson
            learning["full_match"] = match_video.plan(analysis, selected_player_pid, lesson)
            full = learning["full_match"]
            learning["match_recorded"] = bool(full and (
                app_data_root() / ("match-" + full["key"] + ".sha256")).is_file())
    # Enrich only this response, after all coaching decisions and integrity checks.
    replay = _case_replay_bytes(case_id, analysis)
    lesson = learning.get("lesson_moment")
    if lesson and not (case_directory(case_id) / "frames" / ("clip-" + lesson["key"])).exists() and _map_missing(replay):
        learning["map_unavailable"] = renderer.MAP_MESSAGE
    analysis["match_apm_by_pid"] = _case_match_apm(replay, analysis)
    analysis["lesson_activity"] = replay_activity(
        replay, analysis, selected_player_pid, learning.get("lesson_moment"))
    return jsonify(
        {
            "ok": True,
            "manifest": manifest,
            "analysis": analysis,
            "learning": learning,
            "selected_player_pid": selected_player_pid or None,
            "selection_authority": "player_report" if selected_player_pid else "withheld",
            "selection_recovery_required": selection_recovery_required,
        }
    )


@master_intel_api.post("/cases/<case_id>/player-selection")
def select_case_player(case_id: str):
    """Persist one local player-reported replay identity for longitudinal learning."""
    try:
        directory = case_directory(case_id)
        manifest, analysis, _learning_index = load_case_records(case_id)
    except CaseIntegrityError:
        return jsonify({
            "ok": False,
            "error": "Replay case integrity check failed. Re-import the original replay to repair it.",
        }), 409
    except (FileNotFoundError, ValueError, OSError, json.JSONDecodeError):
        return jsonify({"ok": False, "error": "Replay analysis was not found."}), 404
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        return jsonify(ok=False, error="Choose a replay player."), 400
    player_pid = str(payload.get("player_pid") or "").strip()
    if not player_pid or player_pid not in (analysis.get("analysis_by_player") or {}):
        return jsonify({"ok": False, "error": "Choose an available replay player."}), 400
    selection = {
        "schema_version": "1.0",
        "case_id": case_id,
        "selected_player_pid": player_pid,
        "authority": "player_report",
        "selected_at": utc_now(),
    }
    index = build_case_learning_index(analysis, player_pid)
    try:
        # Refresh all case-integrity bindings before the player report commit marker.
        persist_case_records(case_id, manifest, analysis, index)
        _atomic_write_json(directory / "player-selection.json", selection)
    except (OSError, CaseIntegrityError):
        return jsonify({"ok": False, "error": "Replay identity could not be saved locally."}), 503
    if (payload.get("prepare_lesson") is True
            and (analysis.get("source") or {}).get("evidence_class") == "observed_replay"):
        try:
            _present_team_case(manifest, analysis)
            info = _video_info(case_id, analysis, _selected_history())
            if info.get("player_pid") == player_pid and info["state"] in ("missing", "incomplete"):
                _video_queue().submit("lesson", case_id, player_pid, info["key"])
        except (OSError, QueueError, ValueError, KeyError, TypeError):
            # The identity was already saved. Video can retry without misreporting
            # the selection or launching an unguarded renderer.
            return jsonify(ok=True, selection=selection, lesson_retry=True)
    return jsonify({"ok": True, "selection": selection})


@master_intel_api.get("/player-packs")
def player_packs():
    return jsonify({"ok": True, "packs": [pack_summary(pack) for pack in load_player_packs()]})


@master_intel_api.get("/players")
def players():
    return jsonify({"ok": True, "players": flatten_players()})


@master_intel_api.post("/player-packs/import")
def import_player_pack():
    upload = request.files.get("pack")
    if upload is None:
        return jsonify({"ok": False, "error": "Choose a local player-pack JSON file."}), 400
    filename = Path(upload.filename or "player-pack.json").name
    if not filename.lower().endswith((".json", ".sc2pack")):
        return jsonify({"ok": False, "error": "Expected a .json or .sc2pack file."}), 400
    payload = upload.read(MAX_PACK_BYTES + 1)
    if len(payload) > MAX_PACK_BYTES:
        return jsonify({"ok": False, "error": "Player pack exceeds the 5 MB Milestone 0 safety limit."}), 413
    try:
        decoded = json.loads(payload.decode("utf-8"))
        result = store_player_pack(decoded, source_filename=filename)
    except UnicodeDecodeError:
        return jsonify({"ok": False, "error": "Player pack must be UTF-8 JSON."}), 400
    except (json.JSONDecodeError, ValueError) as exc:
        return jsonify({"ok": False, "error": str(exc)}), 422
    return jsonify({"ok": True, "pack": result})


@master_intel_api.post("/demo/install")
def install_demo():
    path = bundled_demo_path()
    if not path.is_file():
        return jsonify({"ok": False, "error": "Bundled demonstration pack is missing."}), 503
    try:
        result = store_player_pack(_read_json(path), source_filename=path.name)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return jsonify({"ok": False, "error": f"Bundled demonstration pack is invalid: {exc}"}), 503
    return jsonify({"ok": True, "pack": result})


@master_intel_api.delete("/player-packs/<pack_id>")
def remove_pack(pack_id: str):
    try:
        path = _safe_pack_path(pack_id)
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    if not path.exists():
        return jsonify({"ok": False, "error": "Player pack was not found."}), 404
    path.unlink()
    return jsonify({"ok": True, "removed": pack_id})


@master_intel_api.get("/offline-policy")
def offline_policy():
    return jsonify(
        {
            "ok": True,
            "guarantee": "Core journeys run without internet access. No replay, player pack, or coaching record is uploaded.",
            "automatic_update_checks": False,
            "network_required": False,
            "connect_policy": "self_only",
            "manual_update_steps": [
                "Obtain a trusted installer or portable package outside the application.",
                "Open Settings and select the local package to review its filename, type, and size.",
                "Close SC2 Master Coach before running the installer or replacing the portable folder.",
                "Keep a backup of the local data directory before major upgrades.",
            ],
        }
    )
