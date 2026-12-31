"""The case API can read match averages without rewriting existing evidence."""

from hashlib import sha256
from types import SimpleNamespace
import bz2
import json
import zlib

from flask import Flask
import mpyq
import pytest

import master_intel as intel


def _member(monkeypatch, payload, *, size, flags=None):
    """Supply just the MPQ directory. Read and decode the actual payload."""
    single = mpyq.MPQ_FILE_EXISTS | mpyq.MPQ_FILE_SINGLE_UNIT
    block = SimpleNamespace(offset=0, size=size, archived_size=len(payload),
                            flags=flags if flags is not None else single | mpyq.MPQ_FILE_COMPRESS)

    def archive(stream, listfile):
        assert listfile is False

        def lookup(name):
            assert name == "replay.gamemetadata.json"
            return SimpleNamespace(block_table_index=0)

        return SimpleNamespace(file=stream, header={"offset": 0}, block_table=[block],
                               get_hash_table_entry=lookup)

    monkeypatch.setattr(mpyq, "MPQArchive", archive)


@pytest.fixture
def case(monkeypatch, tmp_path):
    app = Flask(__name__)
    app.register_blueprint(intel.master_intel_api)
    app.config.update(TESTING=True, MAX_CONTENT_LENGTH=1024 * 1024)
    monkeypatch.setenv("SC2_MASTER_COACH_WORKSPACE", str(tmp_path))

    def make(replay, *, evidence="observed_replay"):
        digest = sha256(replay).hexdigest()
        case_id = digest[:16]
        path = tmp_path / case_id
        path.mkdir()
        (path / "replay.SC2Replay").write_bytes(replay)
        analysis = {
            "case": {"id": case_id},
            "source": {"digest_sha256": digest, "evidence_class": evidence},
            "players": [{"pid": 2, "race": "Protoss"}, {"pid": 5, "race": "Zerg"}],
            "analysis_by_player": {"2": {}, "5": {}},
        }
        manifest = {"case_id": case_id, "digest_sha256": digest, "schema_version": "1.1",
                    "replay_file": "replay.SC2Replay", "learning_index_file": "learning-index.json"}
        intel.persist_case_records(case_id, manifest, analysis, {})
        return app.test_client(), "/api/intel/cases/" + case_id, path

    return make


@pytest.mark.parametrize("codec", ["raw", "bz2", "zlib"])
def test_existing_case_uses_pid_and_sc2_match_average(case, monkeypatch, codec):
    record = {"Duration": 1700, "Players": [
        {"PlayerID": 5, "AssignedRace": "Zerg", "APM": 0, "MMR": 1234},
        {"PlayerID": 3, "AssignedRace": "Terr", "APM": 400},
        {"PlayerID": 2, "AssignedRace": "Prot", "SelectedRace": "Rand", "APM": 92.5},
    ]}
    raw = json.dumps(record, indent=4).encode()
    payload = {"raw": raw, "bz2": b"\x10" + bz2.compress(raw),
               "zlib": b"\x02" + zlib.compress(raw)}[codec]
    _member(monkeypatch, payload, size=len(raw))
    client, url, path = case(payload)
    before = {p.name: p.read_bytes() for p in path.glob("*.json")}
    response = client.get(url)
    assert response.status_code == 200
    result = response.get_json()
    assert result["analysis"]["match_apm_by_pid"] == {"2": 92.5, "5": 0}
    assert result["selection_authority"] == "withheld"
    assert result["learning"]["requires_player_selection"]
    assert b"MMR" not in response.data
    assert before == {p.name: p.read_bytes() for p in path.glob("*.json")}
    (path / "replay.SC2Replay").write_bytes(b"different file")
    assert client.get(url).status_code == 409


@pytest.mark.parametrize("invalid", [None, -1, True, "90", float("nan"), float("inf")])
def test_bad_apm_and_duplicate_ids_are_withheld(case, monkeypatch, invalid):
    raw = json.dumps({"Players": [
        {"PlayerID": 2, "APM": invalid},
        {"PlayerID": 5, "APM": 3}, {"PlayerID": 5, "APM": 4},
    ]}).encode()
    _member(monkeypatch, raw, size=len(raw))
    client, url, _ = case(raw)
    assert client.get(url).get_json()["analysis"]["match_apm_by_pid"] == {}


def test_assignment_mismatch_and_non_integer_ids_are_withheld(case, monkeypatch):
    raw = json.dumps({"Players": [
        {"PlayerID": 2, "AssignedRace": "Zerg", "APM": 70},
        {"PlayerID": "5", "APM": 90},
    ]}).encode()
    _member(monkeypatch, raw, size=len(raw))
    client, url, _ = case(raw)
    assert client.get(url).get_json()["analysis"]["match_apm_by_pid"] == {}


@pytest.mark.parametrize("payload,size", [
    (b"{", 1),
    (b"\x10broken", 100),
    (b"\x02broken", 100),
    (b"\x10" + bz2.compress(b" " * 100000 + b"{}"), 100),
    (b"\x02" + zlib.compress(b" " * 100000 + b"{}"), 500),
    (b"{}", intel._METADATA_LIMIT + 1),
])
def test_bad_or_oversized_optional_metadata_does_not_break_review(case, monkeypatch, payload, size):
    _member(monkeypatch, payload, size=size)
    client, url, _ = case(payload)
    response = client.get(url)
    assert response.status_code == 200
    assert response.get_json()["analysis"]["match_apm_by_pid"] == {}


def test_metadata_is_skipped_for_unobserved_evidence(case, monkeypatch):
    monkeypatch.setattr(intel, "_game_metadata", lambda *_: pytest.fail("read synthetic evidence"))
    client, url, _ = case(b"fixture", evidence="simulated")
    assert client.get(url).get_json()["analysis"]["match_apm_by_pid"] == {}


def test_no_metadata_scan_for_history_or_oversized_replay(case, monkeypatch):
    monkeypatch.setattr(intel, "_game_metadata", lambda *_: pytest.fail("unexpected metadata scan"))
    client, url, _ = case(b"larger than configured limit")
    with client.application.app_context():
        assert len(intel.list_recent_cases()) == 1
    client.application.config["MAX_CONTENT_LENGTH"] = 8
    assert client.get(url).get_json()["analysis"]["match_apm_by_pid"] == {}


def test_read_limit_and_unrecognized_archive(case):
    with pytest.raises(ValueError):
        intel._ReplayMetadataStream(b"").read(intel._METADATA_LIMIT + 1)
    client, url, _ = case(b"not a valid archive")
    assert client.get(url).get_json()["analysis"]["match_apm_by_pid"] == {}
