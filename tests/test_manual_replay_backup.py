from pathlib import Path
import os
import subprocess
import sys

import pytest

from case_workspace import create_or_update_case, load_case_records
from replay_engine import demo_analysis


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "manual_replay_backup.py"


def run_backup(*arguments):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, arguments)], capture_output=True, text=True)


def test_snapshot_round_trip_and_failed_restore_keeps_active_data(tmp_path):
    replays = tmp_path / "replays"
    application = tmp_path / "app"
    replays.mkdir()
    (application / "PlayerPacks").mkdir(parents=True)
    (application / "profile").mkdir()
    case = replays / "case.SC2Replay"
    case.write_bytes(b"private replay fixture")
    pack = application / "PlayerPacks" / "pack.json"
    pack.write_bytes(b'{"local": true}')
    snapshot = tmp_path / "backup"
    result = run_backup("create", replays, application, snapshot)
    assert result.returncode == 0, result.stderr
    assert run_backup("create", replays, application, snapshot).returncode != 0
    assert run_backup("create", replays, application, replays / "nested").returncode != 0

    recovered = tmp_path / "recovered"
    result = run_backup("rehearse-restore", snapshot, recovered)
    assert result.returncode == 0, result.stderr
    assert (recovered / "replays" / case.name).read_bytes() == case.read_bytes()
    assert (recovered / "application" / "PlayerPacks" / pack.name).read_bytes() == pack.read_bytes()
    assert (recovered / "application" / "profile").is_dir()

    (snapshot / "replays" / case.name).write_bytes(b"corrupted")
    failed = tmp_path / "failed"
    result = run_backup("rehearse-restore", snapshot, failed)
    assert result.returncode != 0
    assert "do not match" in result.stderr
    assert not failed.exists()
    assert case.read_bytes() == b"private replay fixture"
    assert not list(tmp_path.glob(".sc2-backup-*"))


def test_backup_rejects_linked_source_content(tmp_path):
    replays = tmp_path / "replays"
    replays.mkdir()
    application = tmp_path / "application"
    application.mkdir()
    private = tmp_path / "outside"
    private.mkdir()
    secret = private / "private.txt"
    secret.write_text("private", encoding="utf-8")
    link = application / "linked-folder"
    try:
        if os.name == "nt":
            from _winapi import CreateJunction

            CreateJunction(str(private), str(link))
        else:
            link.symlink_to(private, target_is_directory=True)
    except PermissionError:
        pytest.skip("The host does not permit creation of a filesystem link.")
    output = tmp_path / "backup"
    assert run_backup("create", replays, application, output).returncode != 0
    assert not output.exists()
    assert secret.read_text(encoding="utf-8") == "private"


def test_restored_snapshot_loads_a_content_addressed_case(tmp_path, monkeypatch):
    workspace = tmp_path / "replays"
    application = tmp_path / "application"
    application.mkdir()
    replay = tmp_path / "original.SC2Replay"
    replay.write_bytes(b"explicitly synthetic replay bytes")
    monkeypatch.setenv("SC2_MASTER_COACH_WORKSPACE", str(workspace))
    case = create_or_update_case(replay, demo_analysis())
    manifest, _, _ = load_case_records(case["id"])

    snapshot = tmp_path / "backup"
    result = run_backup("create", workspace, application, snapshot)
    assert result.returncode == 0, result.stderr
    recovered = tmp_path / "recovered"
    result = run_backup("rehearse-restore", snapshot, recovered)
    assert result.returncode == 0, result.stderr

    monkeypatch.setenv("SC2_MASTER_COACH_WORKSPACE", str(recovered / "replays"))
    restored, _, _ = load_case_records(case["id"])
    assert restored["digest_sha256"] == manifest["digest_sha256"]
    assert replay.read_bytes() == b"explicitly synthetic replay bytes"


def test_delete_case_requires_matching_backup_and_preserves_reimport(tmp_path, monkeypatch):
    workspace = tmp_path / "replays"
    application = tmp_path / "application"
    application.mkdir()
    replay = tmp_path / "original.SC2Replay"
    replay.write_bytes(b"synthetic replay for deletion")
    monkeypatch.setenv("SC2_MASTER_COACH_WORKSPACE", str(workspace))
    case_id = create_or_update_case(replay, demo_analysis())["id"]
    active = workspace / case_id
    snapshot = tmp_path / "backup"
    assert run_backup("create", workspace, application, snapshot).returncode == 0
    cached = active / "frames" / "temporary.png"
    cached.write_bytes(b"new cache")
    result = run_backup("delete-case", workspace, case_id, snapshot)
    assert result.returncode != 0
    assert cached.read_bytes() == b"new cache"
    cached.unlink()
    assert run_backup("delete-case", workspace, "../outside", snapshot).returncode != 0
    result = run_backup("delete-case", workspace, case_id, snapshot)
    assert result.returncode == 0, result.stderr
    assert not active.exists()
    assert replay.read_bytes() == b"synthetic replay for deletion"
    assert create_or_update_case(replay, demo_analysis())["id"] == case_id

    pending = workspace / f".delete-{case_id}"
    pending.mkdir()
    (pending / "replay.SC2Replay").write_bytes(replay.read_bytes())
    result = run_backup("delete-case", workspace, case_id, snapshot)
    assert result.returncode == 0, result.stderr
    assert "remains active" in result.stdout
    assert not pending.exists()
    assert load_case_records(case_id)[0]["case_id"] == case_id
