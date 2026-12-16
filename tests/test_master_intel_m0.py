from __future__ import annotations

from io import BytesIO
import json
from pathlib import Path
import subprocess

import pytest


from app import app
from case_workspace import create_or_update_case, load_case_records, persist_case_records
import master_intel
from master_intel import validate_player_pack
from replay_intelligence import build_player_hard_data


ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "static"
MASTER_INTEL = STATIC / "master-intel"


@pytest.fixture()
def local_client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("SC2_MASTER_COACH_WORKSPACE", str(tmp_path / "replays"))
    monkeypatch.setenv("SC2_MASTER_COACH_DATA", str(tmp_path / "app-data"))
    app.config.update(TESTING=True)
    return app.test_client()


def test_replay_stats_respect_sample_timing_and_evidence():
    script = """
      import assert from 'node:assert/strict';
      import { replayStatsAt } from './static/master-intel/routes/replay.js';
      const sample = (second, minerals, gas, evidence_class = 'observed_replay') =>
        ({second, minerals, gas, evidence_class, army_minerals: 0});
      const rows = [
        sample(50, 100, null), sample(40, 999, 999, 'synthetic_demo'),
        sample(30, 0, 20), sample(300, null, 0), sample(310, 900, 900)
      ];
      const result = replayStatsAt(rows, 40);
      assert.equal(result.snapshot.second, 30);
      assert.equal(result.snapshot.army_minerals, 0);
      assert.deepEqual(result.minerals, {value: 50, count: 2, from: 30, to: 50});
      assert.deepEqual(result.gas, {value: 10, count: 2, from: 30, to: 300});
      assert.equal(replayStatsAt(rows, 65).snapshot.second, 50);
      assert.equal(replayStatsAt(rows, 66).snapshot, null);
      assert.equal(replayStatsAt(rows, null).snapshot, null);
      assert.deepEqual(replayStatsAt([sample(0, 0, 0, 'synthetic_demo')], 0),
        {snapshot: null, minerals: null, gas: null});
    """
    subprocess.run(["node", "--input-type=module", "--eval", script], cwd=ROOT, check=True)


def test_bundled_build_orders_and_observed_start_comparison(local_client):
    response = local_client.get("/master-intel/assets/starcraft2-ai-build-orders.json")
    assert response.status_code == 200
    catalog = response.get_json()
    builds = catalog["builds"]
    assert catalog["source"] == "https://www.starcraft2.ai/en/build-orders"
    assert len({build["id"] for build in builds}) == 51
    assert {race: sum(build["race"] == race for build in builds) for race in (
        "Terran", "Protoss", "Zerg"
    )} == {"Terran": 17, "Protoss": 19, "Zerg": 15}

    script = """
      import assert from 'node:assert/strict';
      import { readFileSync } from 'node:fs';
      import { compareBuildStarts } from './static/master-intel/routes/build-orders.js';
      const catalog = JSON.parse(readFileSync('./static/master-intel/assets/starcraft2-ai-build-orders.json'));
      const build = catalog.builds.find((row) => row.id === 'zerg-2base-muta-zvz');
      const event = (unit_type, second, phase = 'started', evidence_class = 'observed_replay') =>
        ({ unit_type, second, phase, evidence_class });
      const evidence = {
        race: 'Zerg', matchup: 'ZvZ', evidenceClass: 'observed_replay',
        events: [
          event('Hatchery', 0),
          event('Extractor', 180), event('Extractor', 70),
          event('Spire', 256, 'completed'), event('Spire', 260),
          event('RoachWarren', 188, 'started', 'synthetic_demo')
        ]
      };
      assert.deepEqual(compareBuildStarts(build, evidence), [
        { label: 'Extractor', referenceSecond: 68, actualSecond: 70 },
        { label: 'Spire', referenceSecond: 245, actualSecond: 260 }
      ]);
      for (const overrides of [{race: 'Terran'}, {matchup: 'ZvT'}, {evidenceClass: 'synthetic_demo'}]) {
        assert.deepEqual(compareBuildStarts(build, {...evidence, ...overrides}), []);
      }
      for (const label of ['Spire + Extractor', 'Spire / Extractor', 'Spire x2', 'Spire (2nd)']) {
        assert.deepEqual(compareBuildStarts({...build, steps: [{label, entity: 'Spire', second: 245}]}, evidence), []);
      }
    """
    subprocess.run(["node", "--input-type=module", "--eval", script], cwd=ROOT, check=True)


def _pack(pack_id: str = "local.reference-pack") -> dict:
    return {
        "schema_version": "0.1",
        "pack_id": pack_id,
        "title": "Local Reference Pack",
        "publisher": "Test Publisher",
        "pack_version": "1.0.0",
        "patch_coverage": ["5.0.16b"],
        "players": [
            {
                "player_id": "reference-p",
                "display_name": "Reference P",
                "race": "Protoss",
                "aliases": ["RefP"],
                "identity": {"verified": False, "confidence": "unverified"},
                "coverage": {"replay_count": 4, "matchups": ["PvT"]},
                "dossier": {"build_families": ["Information-First Triple"]},
            }
        ],
    }


def _owned_learning_analysis(played_at: str = "2026-08-27T12:00:00Z") -> dict:
    def sample(second, workers, minerals, used=20, made=30):
        return {"second": second, "workers": workers, "bases": 1, "minerals": minerals, "gas": 0, "bank": minerals, "food_used": used, "food_made": made, "army_value": 0, "resources_lost": 0, "resources_killed": 0}
    samples = [sample(0, 12, 100), sample(60, 18, 250), sample(120, 24, 400, 40, 40), sample(130, 25, 425, 41, 41), sample(140, 26, 450, 42, 50), sample(240, 38, 600), sample(300, 44, 700), sample(360, 50, 800)]
    replay = {"map": "Cohort LE", "release": "5.0.16", "duration_seconds": 360, "type": "1v1", "date": played_at}
    player = build_player_hard_data(replay=replay, player={"pid": 1, "race": "Protoss", "team": 1}, matchup="PvT", resource_samples=samples, build_events=[{"second": 125, "unit": "Pylon", "kind": "supply", "phase": "started"}], source={"parser": "fixture", "evidence_class": "observed_replay"})
    opponent = build_player_hard_data(replay=replay, player={"pid": 2, "race": "Terran", "team": 2}, matchup="TvP", resource_samples=samples, build_events=[], source={"parser": "fixture", "evidence_class": "observed_replay"})
    return {"replay": {"map": "Cohort LE", "duration": 360, "duration_seconds": 360, "game_version": "5.0.16", "release": "5.0.16", "type": "1v1", "date": played_at}, "source": {"parser": "fixture", "evidence_class": "observed_replay"}, "players": [{"pid": 1, "name": "Local Player", "race": "Protoss", "team": 1}, {"pid": 2, "name": "Opponent", "race": "Terran", "team": 2}], "analysis_by_player": {"1": {"matchup": "PvT", "hard_data": player}, "2": {"matchup": "TvP", "hard_data": opponent}}}


def test_master_intel_is_default_and_legacy_hud_remains_explicit(local_client):
    home = local_client.get("/")
    assert home.status_code == 200
    html = home.get_data(as_text=True)
    assert "Master Intel · Offline by design" in html
    assert 'src="/master-intel/app.js"' in html
    assert "Practice with guided coaching" in html
    assert "Command HUD" not in html

    legacy = local_client.get("/hud")
    assert legacy.status_code == 200
    legacy_html = legacy.get_data(as_text=True)
    assert "Guided Execution" in legacy_html
    assert "Return to Practice" in legacy_html
    assert 'src="/v110-hud.js"' in legacy_html


def test_offline_boundary_disables_background_update_and_external_connections(local_client):
    response = local_client.get("/api/intel/status")
    assert response.status_code == 200
    body = response.get_json()
    assert body["offline_only"] is True
    assert body["network_required"] is False
    assert body["automatic_updates"] is False
    assert body["connect_policy"] == "self_only"

    headers = local_client.get("/").headers
    csp = headers["Content-Security-Policy"]
    assert "connect-src 'self'" in csp
    assert "object-src 'none'" in csp
    assert "frame-ancestors 'none'" in csp
    assert headers["Referrer-Policy"] == "no-referrer"

    check = local_client.get("/api/update/check")
    assert check.status_code == 200
    update = check.get_json()
    assert update["manual_only"] is True
    assert update["automatic"] is False
    assert update["available"] is False
    assert "release_url" not in update

    open_update = local_client.post("/api/update/open")
    assert open_update.status_code == 409
    assert open_update.get_json()["manual_only"] is True


def test_master_intel_active_assets_have_no_external_runtime_urls():
    paths = [ROOT / "app.py", ROOT / "master_intel.py", STATIC / "index.html"]
    paths.extend(MASTER_INTEL.rglob("*.js"))
    paths.extend(MASTER_INTEL.rglob("*.css"))
    for path in paths:
        content = path.read_text(encoding="utf-8")
        assert "https://" not in content, path
        assert "http://" not in content, path


def test_bundled_demo_installs_locally_and_keeps_identity_boundary(local_client):
    install = local_client.post("/api/intel/demo/install")
    assert install.status_code == 200
    summary = install.get_json()["pack"]
    assert summary["synthetic"] is True
    assert summary["player_count"] == 3
    assert summary["integrity_sha256"]

    players = local_client.get("/api/intel/players").get_json()["players"]
    assert {row["race"] for row in players} == {"Protoss", "Terran", "Zerg"}
    assert all(row["synthetic"] is True for row in players)
    assert all(row["identity_label"] == "Unverified" for row in players)
    assert all(row["identity"]["verified"] is False for row in players)

    status = local_client.get("/api/intel/status").get_json()
    assert status["pack_count"] == 1
    assert status["player_count"] == 3


def test_player_pack_import_validates_integrity_identity_and_local_removal(local_client):
    payload = json.dumps(_pack()).encode("utf-8")
    imported = local_client.post(
        "/api/intel/player-packs/import",
        data={"pack": (BytesIO(payload), "reference.json")},
        content_type="multipart/form-data",
    )
    assert imported.status_code == 200
    pack = imported.get_json()["pack"]
    assert pack["pack_id"] == "local.reference-pack"
    assert pack["player_count"] == 1
    assert pack["integrity_sha256"]

    stored = local_client.get("/api/intel/player-packs").get_json()["packs"]
    assert len(stored) == 1
    assert stored[0]["publisher"] == "Test Publisher"

    removed = local_client.delete("/api/intel/player-packs/local.reference-pack")
    assert removed.status_code == 200
    assert removed.get_json()["removed"] == "local.reference-pack"
    assert local_client.get("/api/intel/player-packs").get_json()["packs"] == []


def test_local_service_rejects_dns_rebinding_and_cross_origin_mutation(local_client):
    rejected_host = local_client.get("/", headers={"Host": "evil.test"})
    assert rejected_host.status_code == 403
    rejected_origin = local_client.post(
        "/api/intel/demo/install",
        headers={"Origin": "http://evil.test", "Host": "127.0.0.1"},
    )
    assert rejected_origin.status_code == 403
    rejected_fetch = local_client.get("/api/intel/status", headers={"Sec-Fetch-Site": "cross-site"})
    assert rejected_fetch.status_code == 403
    allowed_dynamic_port = local_client.post(
        "/api/intel/demo/install",
        headers={"Origin": "http://127.0.0.1:43123", "Host": "127.0.0.1:43123"},
    )
    assert allowed_dynamic_port.status_code == 200


def test_player_pack_verified_flag_remains_a_publisher_claim(local_client):
    pack = _pack("local.claimed-reference")
    pack["players"][0]["identity"] = {"verified": True, "confidence": "high"}
    imported = local_client.post(
        "/api/intel/player-packs/import",
        data={"pack": (BytesIO(json.dumps(pack).encode("utf-8")), "claimed.json")},
        content_type="multipart/form-data",
    )
    assert imported.status_code == 200
    player = local_client.get("/api/intel/players").get_json()["players"][0]
    assert player["identity_label"] == "Publisher-declared"
    assert player["identity_trust"] == "publisher_declared"
    assert player["identity"]["verified"] is False
    assert player["identity"]["publisher_declared_verified"] is True
    assert player["identity"]["independently_verified"] is False
    assert player["identity_confidence"] == "unverified"
    assert player["publisher_declared_confidence"] == "high"


def test_player_pack_trust_is_revalidated_and_ids_are_globally_unambiguous(local_client):
    synthetic = _pack("local.synthetic-pack")
    synthetic["synthetic"] = True
    synthetic["players"][0]["synthetic"] = False
    installed = local_client.post(
        "/api/intel/player-packs/import",
        data={"pack": (BytesIO(json.dumps(synthetic).encode("utf-8")), "synthetic.json")},
        content_type="multipart/form-data",
    )
    assert installed.status_code == 200
    assert local_client.get("/api/intel/players").get_json()["players"][0]["synthetic"] is True

    collision = _pack("local.colliding-pack")
    rejected = local_client.post(
        "/api/intel/player-packs/import",
        data={"pack": (BytesIO(json.dumps(collision).encode("utf-8")), "collision.json")},
        content_type="multipart/form-data",
    )
    assert rejected.status_code == 422
    assert "unique across installed packs" in rejected.get_json()["error"]

    path = master_intel.player_pack_root() / "local.synthetic-pack.json"
    tampered = json.loads(path.read_text(encoding="utf-8"))
    tampered["players"][0]["display_name"] = "Tampered identity"
    path.write_text(json.dumps(tampered), encoding="utf-8")
    assert local_client.get("/api/intel/player-packs").get_json()["packs"] == []
    assert local_client.get("/api/intel/players").get_json()["players"] == []


def test_player_pack_rejects_path_escape_duplicates_and_unsupported_identity():
    with pytest.raises(ValueError, match="pack_id"):
        validate_player_pack(_pack("../../escape"))

    duplicate = _pack()
    duplicate["players"].append(dict(duplicate["players"][0]))
    with pytest.raises(ValueError, match="Duplicate player_id"):
        validate_player_pack(duplicate)

    invalid_race = _pack()
    invalid_race["players"][0]["race"] = "XelNaga"
    with pytest.raises(ValueError, match="unsupported race"):
        validate_player_pack(invalid_race)


def test_replay_case_persists_patch_matchup_and_survives_restart(local_client, tmp_path: Path):
    replay = tmp_path / "sample.SC2Replay"
    replay.write_bytes(b"local-replay-fixture")
    analysis = {
        "replay": {
            "map": "Offline Test Map",
            "duration": 482,
            "game_version": "5.0.16b",
        },
        "players": [
            {"pid": 1, "name": "Local Player", "play_race": "Protoss"},
            {"pid": 2, "name": "Opponent", "play_race": "Terran"},
        ],
        "analysis_by_player": {"1": {"matchup": "PvT"}},
    }
    case = create_or_update_case(replay, analysis)
    assert case["patch"] == "5.0.16b"
    assert case["matchup"] == "PvT"

    recent = local_client.get("/api/intel/recent?limit=5")
    assert recent.status_code == 200
    games = recent.get_json()["games"]
    assert games[0]["case_id"] == case["id"]
    assert games[0]["patch"] == "5.0.16b"
    assert games[0]["matchup"] == "PvT"
    assert games[0]["analysis_available"] is True
    assert games[0]["source_evidence_class"] == "unknown"

    detail = local_client.get(f"/api/intel/cases/{case['id']}")
    assert detail.status_code == 200
    detail_body = detail.get_json()
    manifest = detail_body["manifest"]
    assert manifest["schema_version"] == "1.1"
    assert manifest["digest_sha256"]
    assert manifest["created_at"]
    assert manifest["updated_at"]
    assert detail_body["learning"]["status"] == "withheld"
    assert detail_body["learning"]["requires_player_selection"] is True
    assert "Choose which replay player is you" in detail_body["learning"]["reason"]

    invalid_player = local_client.get(f"/api/intel/cases/{case['id']}?player_pid=999")
    assert invalid_player.status_code == 200
    assert invalid_player.get_json()["selected_player_pid"] is None
    assert invalid_player.get_json()["selection_authority"] == "withheld"

    selected_player = local_client.get(f"/api/intel/cases/{case['id']}?player_pid=1")
    assert selected_player.status_code == 200
    assert selected_player.get_json()["learning"]["status"] == "withheld"

    selected = local_client.post(
        f"/api/intel/cases/{case['id']}/player-selection", json={"player_pid": "1"}
    )
    assert selected.status_code == 200
    assert selected.get_json()["selection"]["authority"] == "player_report"
    assert (Path(case["workspace"]) / "player-selection.json").is_file()
    restored = local_client.get(f"/api/intel/cases/{case['id']}").get_json()
    assert restored["selected_player_pid"] == "1"
    assert restored["selection_authority"] == "player_report"


def _team_case(tmp_path: Path, *, resources=None, game="teams", played_at="2026-08-27T12:00:00Z",
               configure=None, combat_events=None, combat_streams=None):
    replay = tmp_path / f"{game}.SC2Replay"
    replay.write_bytes(f"synthetic-six-player-case:{game}".encode())
    analysis = _owned_learning_analysis(played_at)
    analysis["replay"]["type"] = "3v3"
    players = [
        {"pid": pid, "team": 1 if pid <= 3 else 2, "name": f"Player {pid}", "race": race}
        for pid, race in enumerate(("Terran", "Protoss", "Zerg", "Terran", "Zerg", "Zerg"), 1)
    ]
    analysis["players"] = players
    if configure:
        configure(analysis)
    analysis["analysis_by_player"] = {
        str(p["pid"]): {"matchup": "TvP", "strategy_narrative": "Untrusted duel advice"}
        for p in players
    }
    if combat_events is not None:
        analysis["analysis_by_player"]["2"]["combat_events"] = combat_events
    for pid, events in (combat_streams or {}).items():
        analysis["analysis_by_player"][str(pid)]["combat_events"] = events
    analysis["analysis_by_player"]["2"]["hard_data"] = build_player_hard_data(
        replay=analysis["replay"], player=players[1], matchup="PvT", source=analysis["source"],
        resource_samples=[
            {"second": t, "workers": min(12 + t // 10, 34), "minerals": 125, "gas": 0,
             **(resources(t) if resources else {})}
            for t in range(0, min(300, analysis["replay"]["duration_seconds"]) + 1, 10)
        ],
        build_events=[],
    )
    return create_or_update_case(replay, analysis)


def _selected_team_url(client, tmp_path, game, day, *, configure=None, **options):
    def name_player(analysis):
        analysis["players"][1]["name"] = "Silver Comet"
        if configure:
            configure(analysis)

    case = _team_case(tmp_path, game=game, played_at=f"2026-08-{day:02d}T12:00:00Z",
                      configure=name_player, **options)
    url = f"/api/intel/cases/{case['id']}"
    assert client.post(f"{url}/player-selection", json={"player_pid": "2"}).status_code == 200
    return url


def _team_loss(analysis):
    for player in analysis["players"]:
        player["result"] = "Loss" if player["team"] == 1 else "Win"


def _combat(second, unit="Zealot", *, owner=2, killer=4, kind="died"):
    return {
        "second": second, "unit_type": unit, "owner_pid": owner, "kind": kind,
        "category": "worker" if unit == "Probe" else "army",
        **({"killer_pid": killer} if kind == "died" else {}),
    }


def _fight(second, owner, killer, x=40, y=40, **extra):
    unit = {1: "Marine", 2: "Zealot", 3: "Zergling", 4: "Marine", 5: "Zergling", 6: "Roach"}[owner]
    return dict(_combat(second, unit, owner=owner, killer=killer), x=x, y=y, **extra)


def _clip_case(client, tmp_path):
    url = _selected_team_url(
        client, tmp_path, "clips", 20,
        configure=lambda a: a["replay"].update(tracker_duration_seconds=504, duration_seconds=360, build=90000),
        combat_streams={1: [], 2: [_fight(t, 2, 4) for t in (100, 110, 115)], 3: [], 4: [], 5: [], 6: []},
    )
    moments = client.get(url).get_json()["learning"]["clip_moments"]
    combat = next(m for m in moments if m["event_start_loop"] == 1600)
    assert combat["start_loop"] == 1600 - 336
    assert combat["end_loop"] == combat["event_end_loop"] + 336
    return url, combat


@pytest.mark.parametrize("version", [1, 2, 3, 4, 5, 6], ids=["single-pass", "old-color-decode", "no-warnings", "no-routes", "no-savings", "no-battle"])
def test_3v3_clip_capture_rejects_obsolete_cache(local_client, tmp_path, monkeypatch, version):
    from hashlib import sha256
    import sc2_frame_capture

    url, moment = _clip_case(local_client, tmp_path)
    digest = local_client.get(url).get_json()["analysis"]["source"]["digest_sha256"]
    old_identity = [version, digest, "2", moment["start_loop"], moment["end_loop"], moment["loops_per_second"]]
    old_key = sha256(json.dumps(old_identity).encode()).hexdigest()[:32]
    old = master_intel.case_directory(url.rsplit("/", 1)[1]) / "frames" / f"clip-{old_key}"
    old.mkdir(parents=True)
    (old / "clip.json").write_text(json.dumps({"loops": [moment["start_loop"], moment["end_loop"]]}))
    monkeypatch.setattr(sc2_frame_capture, "capture_replay_clip", lambda *a, **kw: pytest.fail("stale clip request"))
    assert moment["key"] != old_key
    assert local_client.post(f"{url}/clips/{old_key}", json={"player_pid": "2"}).status_code == 404


def test_3v3_clip_capture_uses_server_window_and_cached_pair(local_client, tmp_path, monkeypatch):
    import sc2_frame_capture

    calls = []

    def render(req, *, start_loop, end_loop, fps, loops_per_second):
        calls.append((req.player_id, start_loop, end_loop, loops_per_second))
        for index in range(2):
            (req.output_dir / f"{index:06d}.jpg").write_bytes(b"mock paired frame")
        return {"loops": [start_loop, end_loop], "fps": fps}

    monkeypatch.setattr(sc2_frame_capture, "capture_replay_clip", render)
    url, moment = _clip_case(local_client, tmp_path)
    clip = f"{url}/clips/{moment['key']}"
    for _ in range(2):
        reply = local_client.post(clip, json={"player_pid": "2"})
        assert reply.status_code == 200, reply.get_json()
        result = reply.get_json()
        assert result["ok"] and result["loops"] == [moment["start_loop"], moment["end_loop"]]
    assert calls == [(2, moment["start_loop"], moment["end_loop"], 22.4)]
    frame = local_client.get(result["base_url"] + "000001.jpg")
    assert frame.status_code == 200 and frame.data == b"mock paired frame"
    frame.close()
    assert local_client.post(clip, json={"player_pid": "3"}).status_code == 409
    assert local_client.post(f"{url}/clips/unknown", json={"player_pid": "2"}).status_code == 400
    assert local_client.post(f"{url}/clips/{'0' * 32}", json={"player_pid": "2"}).status_code == 404
    assert local_client.post(f"{url}/player-selection", json={"player_pid": "1"}).status_code == 200
    assert local_client.post(clip, json={"player_pid": "2"}).status_code == 409
    assert len(calls) == 1


def test_3v3_clip_capture_selection_change_discards_render(local_client, tmp_path, monkeypatch):
    import sc2_frame_capture

    url, moment = _clip_case(local_client, tmp_path)

    def change_selection(req, *, start_loop, end_loop, **kwargs):
        for index in range(2):
            (req.output_dir / f"{index:06d}.jpg").write_bytes(b"unpublished")
        monkeypatch.setattr(master_intel, "_case_player_selection", lambda _: {"selected_player_pid": "1"})
        return {"loops": [start_loop, end_loop]}

    monkeypatch.setattr(sc2_frame_capture, "capture_replay_clip", change_selection)
    reply = local_client.post(f"{url}/clips/{moment['key']}", json={"player_pid": "2"})
    assert reply.status_code == 409
    assert not list(tmp_path.rglob("*.jpg"))


def test_3v3_clip_capture_runtime_failure_retries(local_client, tmp_path, monkeypatch):
    import sc2_frame_capture

    calls = []

    def unavailable(req, **kwargs):
        calls.append(req.player_id)
        (req.output_dir / "000000.jpg").write_bytes(b"partial")
        raise sc2_frame_capture.CaptureUnavailable("No local replay renderer.")

    monkeypatch.setattr(sc2_frame_capture, "capture_replay_clip", unavailable)
    url, moment = _clip_case(local_client, tmp_path)
    for _ in range(2):
        reply = local_client.post(f"{url}/clips/{moment['key']}", json={"player_pid": "2"})
        assert reply.status_code == 503
        assert reply.get_json()["error"]
    assert calls == [2, 2]


def _coordination(client, tmp_path, streams, result=None):
    def configure(analysis):
        analysis["replay"]["tracker_duration_seconds"] = 504
        if result:
            for player in analysis["players"]:
                player["result"] = result if player["team"] == 1 else ("Loss" if result == "Win" else "Win")

    url = _selected_team_url(client, tmp_path, "coordination", 27, configure=configure,
                             combat_streams=streams)
    return client.get(url).get_json()["learning"]["team_coordination"]


@pytest.mark.parametrize("result", [None, "Win", "Loss"])
def test_3v3_coordination_separates_support_and_parallel_pressure(local_client, tmp_path, result):
    streams = {
        1: [_fight(395, 1, 6, 55, 60)],
        2: [_fight(390, 2, 4)],
        3: [_fight(398, 3, 5, 91), _fight(401, 3, 5, 95)],
        4: [_fight(400, 4, 2)],
        5: [_fight(389, 5, 1), _fight(393, 5, 1), _fight(399, 5, 3, 90)],
        6: [_fight(395, 6, 3, 105)],
    }
    review = _coordination(local_client, tmp_path, streams, result)
    assert review["status"] == "calculated"
    assert review["tracker_duration"] == 504
    window, = review["windows"]
    assert (window["start_second"], window["end_second"]) == (390, 400)
    assert (window["personal_kills"], window["personal_losses"]) == (1, 1)
    assert (window["ally_kills"], window["ally_losses"], window["ally_pids"]) == (1, 1, [1])
    assert (window["parallel_kills"], window["parallel_losses"]) == (1, 1)
    assert window["parallel_pids"] == [3]
    assert window["first_ally_second"] == 393
    assert window["isolation_candidate"] is False


def test_3v3_coordination_reinforcement_needs_exact_owner_unit_and_temporal_link(local_client, tmp_path):
    def born(second, tag):
        return dict(_combat(second, "Marine", owner=1, kind="born"), unit_id=tag)

    streams = {
        1: [born(99, 10), born(110, 11), born(125, 12), born(160, 13)],
        2: [_fight(100, 2, 4), dict(_combat(105, "Probe", kind="born"), unit_id=14),
            _fight(120, 2, 4, 55, 60)],
        3: [],
        4: [_fight(121, 4, 1, killer_unit_id=10), _fight(122, 4, 3, killer_unit_id=11),
            _fight(123, 4, 1, killer_unit_id=12), _fight(126, 4, 1, killer_unit_id="12"),
            _fight(127, 4, 1, 100, killer_unit_id=12), _fight(130, 4, 2, killer_unit_id=14),
            _fight(180, 4, 1, killer_unit_id=13)],
        5: [], 6: [],
    }
    window, = _coordination(local_client, tmp_path, streams)["windows"]
    assert window["reinforcement"] == {"pid": 1, "unit_type": "Marine", "born_second": 160, "second": 180}
    assert window["isolation_candidate"] is True
    assert window["first_ally_second"] is None


def test_3v3_coordination_limits_windows_and_rejects_ambiguous_or_late_reinforcements(local_client, tmp_path):
    streams = {pid: [] for pid in range(1, 7)}
    for second in (40, 150, 260, 370):
        streams[2].extend([_fight(second, 2, 4), _fight(second + 10, 2, 4)])
        for offset, tag in ((11, second), (12, second), (13, second + 1)):
            streams[1].append(dict(_combat(second + offset, "Marine", owner=1, kind="born"), unit_id=tag))
        streams[4].extend([_fight(second + 20, 4, 1, killer_unit_id=second),
                           _fight(second + 71, 4, 1, killer_unit_id=second + 1)])
    windows = _coordination(local_client, tmp_path, streams)["windows"]
    assert len(windows) == len({row["start_second"] for row in windows}) == 3
    assert all(row["reinforcement"] is None for row in windows)


@pytest.mark.parametrize("issue", ["missing-stream", "wrong-owner", "friendly-fire", "too-far", "too-late"])
def test_3v3_coordination_withholds_unreliable_pairs(local_client, tmp_path, issue):
    streams = {pid: [] for pid in range(1, 7)}
    streams[2] = [_fight(100, 2, 4), {
        "missing-stream": _fight(110, 2, 4), "wrong-owner": _fight(110, 1, 4),
        "friendly-fire": _fight(110, 2, 1), "too-far": _fight(110, 2, 4, 66),
        "too-late": _fight(121, 2, 4),
    }[issue]]
    if issue == "missing-stream":
        del streams[6]
    review = _coordination(local_client, tmp_path, streams)
    assert review["status"] == "withheld"
    assert review["reason"]


def test_3v3_coordination_missing_position_prevents_isolation_claim(local_client, tmp_path):
    streams = {pid: [] for pid in range(1, 7)}
    streams[2] = [_fight(100, 2, 4), _fight(110, 2, 4)]
    streams[1] = [_combat(105, "Marine", owner=1)]
    window, = _coordination(local_client, tmp_path, streams)["windows"]
    assert window["isolation_candidate"] is False
    assert window["reinforcement"] is None


def test_3v3_loss_review_ranks_personal_windows_and_counts_only_later_army_births(local_client, tmp_path):
    events = [
        _combat(45), _combat(50),
        _combat(140), _combat(146), _combat(150, killer=5), _combat(153, "Probe"),
        _combat(165, "Stalker", kind="born"), _combat(170, "Stalker", kind="born"),
        _combat(175, "Probe", kind="born"), _combat(180, owner=1, kind="born"),
        _combat(235, kind="born"), _combat(260), _combat(265),
    ]
    url = _selected_team_url(local_client, tmp_path, "loss", 27, configure=_team_loss,
                             combat_events=events)
    review = local_client.get(url).get_json()["learning"]["loss_review"]
    assert review["status"] == "calculated"
    assert [window["start_second"] for window in review["windows"]] == [140, 45, 260]
    main = review["windows"][0]
    assert 153 <= main["end_second"] <= 160
    assert main["army_lost"] == {"Zealot": 3}
    assert main["workers_lost"] == 1
    assert main["reinforcements"] == {"Stalker": 2}
    assert review["priorities"]
    assert all(row["title"] and row["action"] for row in review["priorities"])


def test_3v3_loss_review_rejects_unattributed_deaths_and_isolated_losses(local_client, tmp_path):
    events = [
        _combat(80), _combat(81, owner=1), _combat(82, killer=3), _combat(83, killer=2),
        _combat(84, killer=None), _combat(85, killer=99), _combat(101),
    ]
    url = _selected_team_url(local_client, tmp_path, "isolated", 26, configure=_team_loss,
                             combat_events=events)
    review = local_client.get(url).get_json()["learning"]["loss_review"]
    assert review["status"] == "calculated"
    assert review["windows"] == []


def test_team_combat_filters_friendly_fire_and_tracks_late_births():
    from types import SimpleNamespace as Record
    from replay_engine import _combat_events

    players = [{"pid": 1, "team": 1}, {"pid": 2, "team": 1}, {"pid": 3, "team": 2}]
    unit = Record(owner=Record(pid=1), name="Zealot")
    events = [Record(name="UnitDiedEvent", frame=16*390, unit=unit, killing_player_id=k)
              for k in (None, 1, 2, 3)]
    events.extend(Record(name="UnitBornEvent", frame=16*t, control_pid=1, upkeep_pid=1,
                         unit_type_name="Stalker") for t in (420, 421))
    result = _combat_events(events, players, 420)
    assert [(e["kind"], e["second"]) for e in result[1]] == [("died", 390), ("born", 420)]
    assert result[1][0]["killer_pid"] == 3
    assert not result[2] and not result[3]


def test_team_postgame_preserves_unknown_outcome_and_late_tracker_time(local_client, tmp_path):
    events = [_combat(380), _combat(385), _combat(391, "Stalker", kind="born")]
    url = _selected_team_url(local_client, tmp_path, "unknown", 23, combat_events=events,
                             configure=lambda a: a["replay"].update(tracker_duration_seconds=504))
    learning = local_client.get(url).get_json()["learning"]
    assert learning["loss_review"]["status"] == "withheld"
    report = learning["postgame_review"]
    assert report["outcome"] == "unknown"
    assert report["army_lost"] == {"Zealot": 2}
    assert report["army_born"] == {"Stalker": 1}
    assert report["windows"][0]["before"] is None
    assert report["windows"][0]["after"] is None


def test_short_team_loss_does_not_unlock_opening_coaching(local_client, tmp_path):
    def short(analysis):
        _team_loss(analysis)
        analysis["replay"].update(duration_seconds=120, duration=120)

    url = _selected_team_url(local_client, tmp_path, "short", 23, configure=short,
                             combat_events=[_combat(110), _combat(115)])
    learning = local_client.get(url).get_json()["learning"]
    assert learning["status"] == "withheld"
    assert "one_priority_correction" not in learning
    assert learning["loss_review"]["windows"][0]["recovery_end"] == 120


def test_3v3_loss_review_distinguishes_empty_tracker_from_missing_data(local_client, tmp_path):
    case = _team_case(tmp_path, configure=_team_loss, combat_events=[])
    url = f"/api/intel/cases/{case['id']}"
    preview = local_client.get(f"{url}?player_pid=2").get_json()["learning"]
    assert not preview.get("loss_review")
    assert local_client.post(f"{url}/player-selection", json={"player_pid": "2"}).status_code == 200
    review = local_client.get(url).get_json()["learning"]["loss_review"]
    assert review["status"] == "calculated"
    assert review["windows"] == []


@pytest.mark.parametrize("scenario", ["win", "unknown", "conflict", "missing-tracker"])
def test_3v3_loss_review_requires_consistent_result_and_tracker(local_client, tmp_path, scenario):
    def configure(analysis):
        if scenario == "unknown":
            return
        _team_loss(analysis)
        if scenario == "win":
            for player in analysis["players"]:
                player["result"] = "Win" if player["team"] == 1 else "Loss"
        if scenario == "conflict":
            analysis["players"][0]["result"] = "Win"

    events = None if scenario == "missing-tracker" else [_combat(80), _combat(90)]
    url = _selected_team_url(local_client, tmp_path, scenario, 26, configure=configure,
                             combat_events=events)
    review = local_client.get(url).get_json()["learning"]["loss_review"]
    assert review["status"] == "withheld"
    assert not review.get("windows")
    if scenario == "missing-tracker":
        assert review["reason"]


def test_3v3_recent_reports_game_time_and_explicit_selection(local_client, tmp_path):
    played_at = "2026-08-04T09:12:00Z"
    case = _team_case(tmp_path, played_at=played_at,
                      configure=lambda a: a["players"][1].update(name="Silver Comet"))
    url = f"/api/intel/cases/{case['id']}"
    assert local_client.get(f"{url}?player_pid=2").status_code == 200
    before = local_client.get("/api/intel/recent").get_json()["games"][0]
    assert before["team_played_at"].replace("+00:00", "Z") == played_at
    assert before["team_player_selected"] is False
    assert local_client.post(f"{url}/player-selection", json={"player_pid": "2"}).status_code == 200
    after = local_client.get("/api/intel/recent").get_json()["games"][0]
    assert after["team_player_selected"] is True
    assert after["team_played_at"] == before["team_played_at"]


@pytest.mark.parametrize(("units", "expected"), [
    ([], "baseline"),
    (["Zealot", "Zealot", "Stalker", "Stalker"], "engagement"),
    (["Zealot", "Zealot", "Zealot", "Stalker"], "composition"),
])
def test_3v3_team_objective_distinguishes_personal_loss_mix(local_client, tmp_path, units, expected):
    url = _selected_team_url(local_client, tmp_path, "mix", 27, configure=_team_loss,
                             resources=lambda t: {"workers": 12 + t // 10},
                             combat_events=[_combat(100 + i, unit) for i, unit in enumerate(units)])
    objective = local_client.get(url).get_json()["learning"]["team_objective"]
    assert objective["code"] == expected
    assert objective["domain"] == expected
    assert all(isinstance(objective[k], str) and objective[k].strip()
               for k in ("title", "action", "measure", "reason"))
    if expected == "composition":
        assert "Zealot" in str(objective)


@pytest.mark.parametrize(("stall", "expected"), [(False, "teamwork"), (True, "economy")])
def test_3v3_team_objective_ranks_repeated_signals(local_client, tmp_path, stall, expected):
    streams = {1: [], 2: [_fight(100 + i, 2, 4) for i in range(4)], 3: [], 4: [], 5: [], 6: []}
    for day in (24, 25):
        url = _selected_team_url(local_client, tmp_path, f"objective-{day}", day, configure=_team_loss,
                                 resources=None if stall else lambda t: {"workers": 12 + t // 10},
                                 combat_streams=streams)
    learning = local_client.get(url).get_json()["learning"]
    assert learning["teamwork_plan"]["key"] == "isolated"
    assert learning["team_objective"]["domain"] == expected
    assert learning["team_objective"]["code"] == (
        "WORKER_CONTINUITY_STALL" if stall else learning["teamwork_plan"]["key"]
    )
    assert local_client.get(url).get_json()["learning"]["team_objective"] == learning["team_objective"]


def test_3v3_team_score_context_tracks_selected_observable_game(local_client, tmp_path):
    def normalize(analysis):
        analysis["players"][1]["name"] = "  SILVER   Comet "

    url = _selected_team_url(local_client, tmp_path, "score-stall", 20, configure=normalize)
    data = local_client.get(url).get_json()
    context = data["learning"]["team_score_context"]
    assert context["player"] == "silver comet"
    assert context["played_at"] == "2026-08-20T12:00:00Z"
    assert context["digest"] == data["analysis"]["source"]["digest_sha256"]
    assert context["fingerprint"]["game_mode"] == "3v3"
    assert context["fingerprint"]["race"] == "Protoss"
    assert context["signals"] == {
        "WORKER_CONTINUITY_STALL": True, "MINERAL_FLOAT_EXPOSURE": False,
        "SUPPLY_BLOCK_EXPOSURE": None,
    }
    later = _selected_team_url(local_client, tmp_path, "score-clear", 21,
                               resources=lambda t: {"workers": 12 + t // 10})
    followup = local_client.get(later).get_json()["learning"]["team_score_context"]
    assert followup["fingerprint"] == context["fingerprint"]
    assert followup["digest"] != context["digest"]
    assert followup["signals"]["WORKER_CONTINUITY_STALL"] is False


@pytest.mark.parametrize("issue", ["short", "duplicate_name"])
def test_3v3_team_score_context_requires_eligible_identity(local_client, tmp_path, issue):
    def configure(analysis):
        if issue == "short":
            analysis["replay"]["duration_seconds"] = 120
        else:
            analysis["players"][0]["name"] = "silver comet"

    url = _selected_team_url(local_client, tmp_path, "score-invalid", 22, configure=configure)
    learning = local_client.get(url).get_json()["learning"]
    assert not learning.get("team_score_context")
    assert "team_score_games" not in learning


def test_3v3_teamwork_drill_requires_consecutive_opportunities(local_client, tmp_path):
    isolated = {1: [], 2: [_fight(100, 2, 4), _fight(115, 2, 4)], 3: [], 4: [], 5: [], 6: []}
    supported = {**isolated, 5: [_fight(105, 5, 1)]}
    late = {**isolated, 5: [_fight(110, 5, 1)]}
    sequence = [
        (isolated, None, 0),
        (isolated, "practice", 0),
        (supported, "repeat", 1),
        (None, "hold", 0),
        (supported, "repeat", 1),
        (isolated, "retry", 0),
        (late, "repeat", 1),
        (late, "review", 2),
    ]
    for day, (streams, stage, streak) in enumerate(sequence, 20):
        url = _selected_team_url(local_client, tmp_path, f"drill-{day}", day, combat_streams=streams)
        plan = local_client.get(url).get_json()["learning"]["teamwork_plan"]
        if stage is None:
            assert plan is None
            continue
        assert (plan["key"], plan["stage"], plan["streak"]) == ("isolated", stage, streak)
        assert plan["next_key"] == ("late" if stage == "review" else None)


def test_3v3_teamwork_tracks_distinct_games(local_client, tmp_path):
    streams = {1: [], 2: [_fight(100, 2, 4), _fight(200, 2, 4), _fight(215, 2, 4)],
               3: [], 4: [_fight(105, 4, 2)], 5: [_fight(103, 5, 3, 110), _fight(210, 5, 1)], 6: []}
    for day in (21, 22, 23):
        url = _selected_team_url(local_client, tmp_path, f"coord-{day}", day,
                                 combat_streams=streams if day != 22 else None)
    games = local_client.get(url).get_json()["learning"]["team_trends"]
    expected = {"isolated": 100, "split": 100, "late": 200}
    assert [g["teamwork"] for g in games] == [expected, None, expected]


def test_3v3_team_history_uses_play_order_and_per_signal_observability(local_client, tmp_path):
    # Save the current game first so import order cannot stand in for play order.
    current = _selected_team_url(local_client, tmp_path, "current", 27)
    missing = _selected_team_url(local_client, tmp_path, "missing-workers", 26,
                                 resources=lambda t: {"workers": None, "minerals": 1200})
    clear = _selected_team_url(local_client, tmp_path, "no-stall", 25,
                               resources=lambda t: {"workers": 12 + t // 10})

    def swap_teams(analysis):
        for player in analysis["players"]:
            player["team"] = 3 - player["team"]
        analysis["players"][1]["name"] = "  SILVER   comet  "

    prior = _selected_team_url(local_client, tmp_path, "prior-stall", 24, configure=swap_teams)
    learning = local_client.get(current).get_json()["learning"]
    trends = learning["team_trends"]
    assert [row["case_id"] for row in trends[:-1]] == [
        url.rsplit("/", 1)[1] for url in (prior, clear, missing)
    ]
    assert trends[-1]["case_id"] in (None, current.rsplit("/", 1)[1])
    assert [row["signals"] for row in trends] == [
        {"WORKER_CONTINUITY_STALL": worker, "MINERAL_FLOAT_EXPOSURE": minerals,
         "SUPPLY_BLOCK_EXPOSURE": None}
        for worker, minerals in [(True, False), (False, False), (None, True), (True, False)]
    ]
    assert learning["team_history"] == [
        {"code": "WORKER_CONTINUITY_STALL", "games": 2, "cohort_games": 3,
         "current": True, "previous": False, "recurring": True},
        {"code": "MINERAL_FLOAT_EXPOSURE", "games": 1, "cohort_games": 4,
         "current": False, "previous": True, "recurring": False},
    ]


def test_3v3_team_trends_show_latest_eight_games_without_truncating_history(local_client, tmp_path):
    current = _selected_team_url(local_client, tmp_path, "current", 27)
    for day in range(26, 18, -1):
        _selected_team_url(local_client, tmp_path, f"prior-{day}", day)
    learning = local_client.get(current).get_json()["learning"]
    assert [row["played_at"].replace("+00:00", "Z") for row in learning["team_trends"]] == [
        f"2026-08-{day}T12:00:00Z" for day in range(20, 28)
    ]
    assert learning["team_history"][0]["cohort_games"] == 9
    games = learning["team_score_games"]
    assert len(games) == len({game["digest"] for game in games}) == 9
    assert games[-1]["digest"] == learning["team_score_context"]["digest"]
    assert games[0]["played_at"] == "2026-08-19T12:00:00Z"
    assert [{k: v for k, v in game.items() if k != "digest"} for game in games[-8:]] == learning["team_trends"]


def test_3v3_team_history_prioritizes_repeated_current_signal(local_client, tmp_path):
    _selected_team_url(local_client, tmp_path, "prior", 25)
    current = _selected_team_url(local_client, tmp_path, "current", 26,
                                 resources=lambda t: {"minerals": 1200})
    learning = local_client.get(current).get_json()["learning"]
    # A new mineral bank appears earlier, but only the worker plateau repeats.
    assert learning["one_priority_correction"]["code"] == "WORKER_CONTINUITY_STALL"
    assert [(row["code"], row["games"]) for row in learning["team_history"]] == [
        ("WORKER_CONTINUITY_STALL", 2), ("MINERAL_FLOAT_EXPOSURE", 1),
    ]
    later = _selected_team_url(local_client, tmp_path, "later", 27,
                               resources=lambda t: {"workers": 12 + t // 10, "minerals": 1200})
    updated = local_client.get(later).get_json()["learning"]
    assert updated["one_priority_correction"]["code"] == "MINERAL_FLOAT_EXPOSURE"
    assert updated["team_history"][1]["current"] is False
    assert updated["team_history"][1]["previous"] is True


def test_3v3_team_history_excludes_unselected_incompatible_and_nonprior_cases(local_client, tmp_path):
    def swap_races(analysis):
        players = analysis["players"]
        players[0]["race"], players[1]["race"] = players[1]["race"], players[0]["race"]

    current = _selected_team_url(local_client, tmp_path, "current", 27)
    _team_case(tmp_path, game="unselected", played_at="2026-08-26T12:00:00Z",
               configure=lambda a: a["players"][1].update(name="Silver Comet"))
    _selected_team_url(local_client, tmp_path, "future", 28)
    _selected_team_url(local_client, tmp_path, "simultaneous", 27)
    for name, change in (
        ("map", lambda a: a["replay"].update(map="Elsewhere")),
        ("patch", lambda a: a["replay"].update(release="5.0.17", game_version="5.0.17")),
        ("different-player", lambda a: a["players"][1].update(name="Other")),
        ("ambiguous", lambda a: a["players"][0].update(name="silver comet")),
        ("same-lineup-different-race", swap_races),
        ("allies", lambda a: a["players"][0].update(race="Zerg")),
        ("opponents", lambda a: a["players"][5].update(race="Protoss")),
    ):
        _selected_team_url(local_client, tmp_path, name, 26, configure=change)
    learning = local_client.get(current).get_json()["learning"]
    assert not learning.get("team_history")
    only, = learning["team_trends"]
    assert only["case_id"] in (None, current.rsplit("/", 1)[1])
    assert only["played_at"].replace("+00:00", "Z") == "2026-08-27T12:00:00Z"


def test_3v3_team_history_withholds_only_conflicting_signals_on_tied_play_times(local_client, tmp_path):
    _selected_team_url(local_client, tmp_path, "stall", 26)
    _selected_team_url(local_client, tmp_path, "no-stall", 26,
                       resources=lambda t: {"workers": 12 + t // 10})
    current = _selected_team_url(local_client, tmp_path, "current", 27)
    learning = local_client.get(current).get_json()["learning"]
    trends = learning["team_trends"]
    assert 1 <= len(trends) <= 2
    if len(trends) == 2:
        assert trends[0]["signals"]["WORKER_CONTINUITY_STALL"] is None
    assert learning["team_history"] == [
        {"code": "MINERAL_FLOAT_EXPOSURE", "games": 0, "cohort_games": 3,
         "current": False, "previous": False, "recurring": False},
    ]


def test_3v3_case_uses_team_rosters_and_requires_a_saved_player_report(local_client, tmp_path: Path):
    case = _team_case(tmp_path)
    matchup = "3v3 · TPZ vs TZZ"
    assert case["matchup"] == matchup
    # Recreate a valid pre-fix generation that labeled two teammates as opponents.
    manifest, stored, index = load_case_records(case["id"])
    for record in (manifest, stored["case"]):
        record.update(matchup="TvP", display_name="Cohort LE TvP")
    persist_case_records(case["id"], manifest, stored, index)
    recent = local_client.get("/api/intel/recent").get_json()["games"][0]
    assert recent["matchup"] == matchup
    assert recent["display_name"] == f"Cohort LE {matchup}"
    url = f"/api/intel/cases/{case['id']}"
    unselected = local_client.get(f"{url}?player_pid=2").get_json()
    assert unselected["learning"]["requires_player_selection"] is True
    assert not unselected["learning"].get("team_trends")
    assert not unselected["learning"].get("team_objective")
    assert not unselected["learning"].get("team_score_context")
    assert "team_score_games" not in unselected["learning"]
    assert unselected["manifest"]["matchup"] == matchup
    assert unselected["analysis"]["case"]["matchup"] == matchup
    for player in unselected["analysis"]["analysis_by_player"].values():
        assert player["matchup"] == matchup
        assert "strategy_narrative" not in player
    assert load_case_records(case["id"])[0]["matchup"] == "TvP"
    assert local_client.post(f"{url}/player-selection", json={"player_pid": "7"}).status_code == 400
    assert local_client.post(f"{url}/player-selection", json={"player_pid": "2"}).status_code == 200
    selected = local_client.get(url).get_json()
    assert selected["selection_authority"] == "player_report"
    assert selected["learning"]["team_matchup"] == matchup
    assert selected["learning"]["one_priority_correction"]["code"] == "WORKER_CONTINUITY_STALL"
    assert "33 workers at 3:30 and 34 at 3:40" in selected["learning"]["one_priority_correction"]["action"]
    assert local_client.post(f"{url}/player-selection", json={"player_pid": "1"}).status_code == 200
    switched = local_client.get(url).get_json()
    assert switched["selected_player_pid"] == "1"
    assert switched["learning"]["status"] == "withheld"


def test_opening_worker_deaths_are_scoped_to_the_owner(monkeypatch, tmp_path):
    from types import SimpleNamespace as Record
    import sc2reader
    from replay_engine import analyze_replay

    players = [Record(pid=i, team_id=1 if i <= 3 else 2, race="Protoss") for i in range(1, 7)]
    events = [
        Record(name="UnitDiedEvent", second=t, unit=Record(owner=owner, name=unit))
        for t, owner, unit in [(210, players[0], "Probe"), (210, players[1], "Probe"),
                               (211, None, "Probe"), (212, players[0], "Zealot"),
                               (301, players[0], "Probe")]
    ]
    replay = Record(type="3v3", frames=6000, players=players, tracker_events=events)
    monkeypatch.setattr(sc2reader, "load_replay", lambda *args, **kwargs: replay)
    result = analyze_replay(tmp_path / "teams.SC2Replay")["analysis_by_player"]
    assert result["1"]["opening_worker_deaths"] == [{"second": 210, "owner_pid": 1, "unit_type": "Probe"}]
    assert result["2"]["opening_worker_deaths"] == [{"second": 210, "owner_pid": 2, "unit_type": "Probe"}]
    assert result["3"]["opening_worker_deaths"] == []


def test_3v3_opening_worker_events_resolve_command_owner_and_separate_births(monkeypatch, tmp_path):
    from types import SimpleNamespace as Record
    import sc2reader
    from replay_engine import analyze_replay

    players = [
        Record(pid=i, team_id=1 if i <= 3 else 2, race=race)
        for i, race in enumerate(("Terran", "Protoss", "Zerg") * 2, 1)
    ]
    births = [
        Record(name="UnitBornEvent", second=t, unit_type_name=unit, control_pid=pid, upkeep_pid=owner)
        for t, unit, pid, owner in [
            (0, "Probe", 2, 2), (220, "Probe", 2, 2), (222, "Zealot", 2, 2),
            (223, "Probe", 2, 5), (300, "SCV", 1, 1), (301, "Drone", 3, 3),
        ]
    ]
    commands = [
        # Raw client indices and resolved tracker player IDs can disagree.
        Record(name="BasicCommandEvent", second=t, ability_name=ability, pid=raw, player=owner)
        for t, ability, raw, owner in [
            (211, "TrainProbe", 1, players[1]), (210, "TrainSCV", 2, players[0]),
            (212, "MorphDrone", 4, players[2]), (213, "TrainProbe", 2, None),
            (214, "CancelTrainProbe", 1, players[1]), (301, "TrainProbe", 1, players[1]),
            (215, "TrainProbe", 2, players[0]),
        ]
    ]
    commands.append(Record(name="BasicCommandEvent", second=216, frame=16 * 217,
                           ability_name="TrainProbe", player=players[1]))
    replay = Record(type="3v3", frames=6000, players=players, tracker_events=births, game_events=commands)
    monkeypatch.setattr(sc2reader, "load_replay", lambda *args, **kwargs: replay)
    rows = analyze_replay(tmp_path / "teams.SC2Replay")["analysis_by_player"]
    assert rows["1"]["opening_worker_events"] == [
        {"second": 210, "owner_pid": 1, "unit_type": "SCV", "kind": "train"},
        {"second": 300, "owner_pid": 1, "unit_type": "SCV", "kind": "born"},
    ]
    assert rows["2"]["opening_worker_events"] == [
        {"second": 211, "owner_pid": 2, "unit_type": "Probe", "kind": "train"},
        {"second": 220, "owner_pid": 2, "unit_type": "Probe", "kind": "born"},
    ]
    assert rows["3"]["opening_worker_events"] == [
        {"second": 212, "owner_pid": 3, "unit_type": "Drone", "kind": "train"}
    ]
    assert all(rows[pid]["opening_worker_events"] == [] for pid in ("4", "5", "6"))


def test_team_worker_scenario_uses_first_affordable_sample_inside_plateau(local_client, tmp_path):
    def resources(t):
        return {
            "minerals": {220: 49, 240: 50}.get(t, 125),
            "food_made": 45, "food_used": 44.5 if t == 230 else 44,
        }

    case = _team_case(tmp_path, resources=resources)
    url = f"/api/intel/cases/{case['id']}"
    assert "worker_scenario" not in local_client.get(url).get_json()["learning"]
    assert local_client.post(f"{url}/player-selection", json={"player_pid": "2"}).status_code == 200
    learning = local_client.get(url).get_json()["learning"]
    assert learning["one_priority_correction"]["evidence_anchor"]["start_second"] == 220
    scenario = learning["worker_scenario"]
    assert scenario["status"] == "calculated" and scenario["summary"]
    assert scenario["evidence_class"] == "hypothetical_budget"
    assert (scenario["mineral_cost"], scenario["supply_cost"]) == (50, 1)
    assert scenario["second"] == 240
    assert (scenario["minerals_before"], scenario["minerals_after"]) == (50, 0)
    assert (scenario["free_supply_before"], scenario["free_supply_after"]) == (1, 0)
    comparison = scenario["timing_comparison"]
    assert comparison["status"] == "calculated"
    assert (comparison["start_second"], comparison["deferred_second"]) == (240, 270)
    assert comparison["deferred_fits"] is True
    assert (comparison["deferred_minerals"], comparison["deferred_free_supply"]) == (125, 1)
    assert comparison["first_shortfall"] is None


def test_worker_budget_distinguishes_intervening_shortfall_from_deferred_sample():
    from replay_intelligence import _worker_scenario

    anchor = {"status": "calculated", "start_second": 220, "end_second": 290}
    first = {"second": 220, "evidence_class": "observed_replay", "minerals": 80, "food_used": 39, "food_made": 40}
    interim = {**first, "second": 230, "minerals": 30, "food_used": 39.5}
    later = {**first, "second": 255, "minerals": 45}

    def compare(rows):
        return _worker_scenario(anchor, rows)["timing_comparison"]

    result = compare([first, interim, later, {**first, "second": 260}])
    assert result["status"] == "calculated"
    assert result["first_shortfall"] == {"second": 230, "minerals_missing": 20, "supply_missing": 0.5}
    assert result["deferred_second"] == 255 and result["deferred_fits"] is False
    assert result["deferred_minerals"] == 45 and result["deferred_free_supply"] == 1
    assert compare([first, {**later, "second": 250}])["first_shortfall"] is None
    assert compare([first, {**interim, "second": 240}, {**later, "second": 265}])["deferred_second"] == 265
    for rows in (
        [first, later],  # 35-second gap
        [first, interim, interim, later],
        [first, {**interim, "minerals": None}, later],
        [first, {**interim, "evidence_class": "synthetic_demo"}, later],
        [first, {**interim, "second": 240}, {**later, "second": 266}],
        [{**first, "second": 275}, {**later, "second": 305}],
    ):
        comparison = compare(rows)
        assert comparison["status"] == "withheld"
        assert "deferred_fits" not in comparison


@pytest.mark.parametrize("used,status", [(None, "withheld"), (44.5, "calculated")])
def test_team_worker_scenario_distinguishes_missing_from_insufficient_supply(local_client, tmp_path, used, status):
    case = _team_case(tmp_path, resources=lambda t: {"food_made": 45, "food_used": used})
    url = f"/api/intel/cases/{case['id']}"
    assert local_client.post(f"{url}/player-selection", json={"player_pid": "2"}).status_code == 200
    scenario = local_client.get(url).get_json()["learning"]["worker_scenario"]
    assert scenario["status"] == status
    assert scenario["second"] is None and scenario["minerals_after"] is None
    assert scenario["summary"]


def test_team_timeline_separates_deaths_from_samples(local_client, tmp_path):
    case = _team_case(tmp_path)
    url = f"/api/intel/cases/{case['id']}"
    assert local_client.post(f"{url}/player-selection", json={"player_pid": "2"}).status_code == 200
    source = local_client.get(url).get_json()
    module = (MASTER_INTEL / "routes" / "replay.js").resolve().as_uri()
    script = """
      import assert from 'node:assert/strict';
      import { readFileSync } from 'node:fs';
      import { teamEconomyTimeline } from MODULE;
      const {analysis, learning} = JSON.parse(readFileSync(0, 'utf8'));
      const player = analysis.analysis_by_player['2'];
      const samples = player.hard_data.fact_envelope.resource_samples;
      const timeline = () => teamEconomyTimeline(analysis, learning);
      assert.equal(timeline().deathsAvailable, false);
      Object.assign(samples[21], {workers:16, food_made:23, food_used:23, minerals:900});
      Object.assign(samples[22], {workers:15, minerals:1050});
      player.opening_worker_deaths = [
        {second:210, owner_pid:2, unit_type:'Probe'}, {second:215, owner_pid:2, unit_type:'Probe'},
        {second:215, owner_pid:3, unit_type:'Drone'}, {second:216, owner_pid:2, unit_type:'Marine'},
        {second:301, owner_pid:2, unit_type:'Probe'}];
      const {rows, deathsAvailable} = timeline();
      assert.ok(deathsAvailable);
      assert.deepEqual(rows.filter(r=>r.deaths.length).map(r=>r.second), [210,215]);
      assert.deepEqual(rows.find(r=>r.second===215).deaths,['Probe']);
      assert.equal(rows.find(r=>r.second===215).sample, undefined);
      assert.equal(rows.find(r=>r.second===210).sample.workers,16);
      assert.equal(rows.find(r=>r.second===220).sample.minerals,1050);
      assert.ok(rows.every((r,i)=>!i || r.second>rows[i-1].second));
      player.opening_worker_deaths = [];
      assert.ok(timeline().rows.every(r=>!r.deaths.length));
      analysis.source.digest_sha256 = 'changed';
      assert.equal(timeline(), null);
    """.replace("MODULE", json.dumps(module))
    subprocess.run(["node", "--input-type=module", "--eval", script], cwd=ROOT,
                   input=json.dumps(source), text=True, check=True)


def test_team_opening_review_separates_player_events_and_team_construction(local_client, tmp_path):
    case = _team_case(tmp_path)
    url = f"/api/intel/cases/{case['id']}"
    assert local_client.post(f"{url}/player-selection", json={"player_pid": "2"}).status_code == 200
    source = local_client.get(url).get_json()
    module = (MASTER_INTEL / "routes" / "replay.js").resolve().as_uri()
    script = """
      import assert from 'node:assert/strict';
      import { readFileSync } from 'node:fs';
      import { teamOpeningReview, correctionDrill } from MODULE;
      const {analysis, learning, manifest} = JSON.parse(readFileSync(0, 'utf8'));
      const player = analysis.analysis_by_player['2'];
      const review = () => teamOpeningReview(analysis, learning);
      const start = (pid, unit, second, phase='started') => ({pid, unit, second, phase, kind:'structure'});
      analysis.build_events = [
        start(4,'Barracks',170), start(2,'Gateway',60), start(1,'Factory',140),
        start(3,'SpawningPool',90,'completed'), start(7,'Forge',100), start(2,'Forge',0),
        start(2,'Forge',210.5), start(2,'Forge',301)
      ];
      const worker = (second, kind, owner_pid=2) => ({second, kind, owner_pid, unit_type:'Probe'});
      player.opening_worker_deaths = [worker(189), worker(200,undefined,1), worker(210)];
      player.opening_worker_events = [
        worker(205,'train'), worker(210,'born'), worker(211,'train',5), worker(255,'train'),
        worker(230,'train'), worker(301,'born'), worker(300,'born')
      ];
      const result = review();
      assert.deepEqual([result.lossSecond,result.trainSecond,result.birthSecond],[210,230,300]);
      const drillFor = pid => correctionDrill(analysis, manifest.case_id, pid, learning, manifest);
      const drill = drillFor(2);
      assert.equal(drill.target, result.drill);
      assert.match(drill.target, /3:40.*5:00/);
      assert.match(drill.why, /3:30.*3:50.*5:00/);
      assert.match(drill.why, /queue idle time.*unknown/i);
      assert.equal(result.tradeoff, '');
      assert.equal(drillFor(1), null);
      assert.deepEqual(result.starts, [
        {pid:2,side:'self',unit:'Gateway',second:60},
        {pid:1,side:'ally',unit:'Factory',second:140},
        {pid:4,side:'opponent',unit:'Barracks',second:170}
      ]);
      analysis.build_events.push(start(1,'Armory',220), start(2,'Forge',225), start(2,'Pylon',240));
      assert.match(drillFor(2).target, /Probe or Forge/);
      assert.match(drillFor(2).why, /Forge at 3:45/);
      delete player.opening_worker_deaths;
      const legacy = review();
      assert.deepEqual([legacy.lossSecond,legacy.trainSecond,legacy.birthSecond],[null,null,null]);
      const anchor = learning.one_priority_correction.evidence_anchor;
      anchor.status = 'withheld';
      assert.equal(review(), null);
      anchor.status = 'calculated';
      analysis.players[0].team = 2;
      assert.equal(review(), null);
      analysis.players[0].team = 1;
      analysis.players[0].pid = 2;
      assert.equal(review(), null);
      assert.equal(drillFor(2), null);
      analysis.players[0].pid = 1;
      analysis.source.digest_sha256 = 'changed';
      assert.equal(review(), null);
      assert.equal(drillFor(2), null);
    """.replace("MODULE", json.dumps(module))
    subprocess.run(["node", "--input-type=module", "--eval", script], cwd=ROOT,
                   input=json.dumps(source), text=True, check=True)


def test_team_opening_patterns_require_ordered_starts_for_the_same_player_and_race():
    module = (MASTER_INTEL / "routes" / "replay.js").resolve().as_uri()
    script = """
      import assert from 'node:assert/strict';
      import { openingPatterns } from MODULE;
      const players = [{pid:1,race:'Terran'}, {pid:2,race:'Protoss'}, {pid:3,race:'Zerg'}];
      const start = (pid,unit,second,side='ally') => ({pid,unit,second,side});
      const patterns = (...starts) => openingPatterns(starts,players);
      const first = start(1,'Barracks',40), second = start(1,'Barracks',72), factory = start(1,'Factory',90);
      const gate = start(2,'Gateway',45), nexus = start(2,'Nexus',83);
      const pool = start(3,'SpawningPool',60), hatch = start(3,'Hatchery',45);
      const rows = patterns(nexus, factory, pool, hatch, second, first, gate);
      assert.deepEqual(rows.map(r => [r.pid,r.label]), [
        [1,'Two Barracks before Factory'], [2,'Gateway before Nexus'], [3,'Hatchery before Spawning Pool']
      ]);
      assert.match(rows[0].evidence, /0:40.*1:12.*1:30/);
      assert.match(rows[1].evidence, /0:45 Gateway.*1:23 Nexus/);
      assert.equal(patterns(pool,{...hatch,second:80})[0].label,'Spawning Pool before Hatchery');
      assert.equal(patterns(gate,nexus,start(2,'Forge',10),start(2,'PhotonCannon',50))[0].label,
                   'Forge before Photon Cannon');
      for (const starts of [
        [first,first,factory], [first,factory,{...second,second:90}], [gate,{...nexus,second:45}],
        [gate,{...nexus,side:'opponent'}], [gate,{...nexus,pid:99}], [gate,{...nexus,second:301}],
        [{...gate,pid:1},{...nexus,pid:1}], [{...gate,second:0},nexus]
      ]) assert.deepEqual(patterns(...starts), []);
    """.replace("MODULE", json.dumps(module))
    subprocess.run(["node", "--input-type=module", "--eval", script], cwd=ROOT, check=True)


def test_team_timing_pairs_distinct_players_first_starts_within_30_seconds():
    module = (MASTER_INTEL / "routes" / "replay.js").resolve().as_uri()
    script = """
      import assert from 'node:assert/strict';
      import { teamTiming } from MODULE;
      const players = ['Terran','Protoss','Zerg','Terran','Zerg','Zerg']
        .map((race,i) => ({pid:i+1,team:i<3?1:2,race}));
      const start = (pid,unit,second) => ({pid,unit,second,side:pid===2?'self':pid<4?'ally':'opponent'});
      const barracks = start(1,'Barracks',50), gateway = start(2,'Gateway',80);
      const cc = start(4,'CommandCenter',91), hatch = start(5,'Hatchery',96);
      const timing = (...starts) => teamTiming(starts,players);
      const pairs = timing(hatch,gateway,cc,barracks,start(1,'Barracks',79));
      assert.equal(pairs.length,2);
      assert.deepEqual(pairs.find(p=>p.side==='own'),
        {side:'own',kind:'production',first:barracks,second:gateway,gap:30});
      assert.deepEqual(pairs.find(p=>p.side==='opponent'),
        {side:'opponent',kind:'expansion',first:cc,second:hatch,gap:5});
      for (const starts of [
        [barracks,start(1,'Barracks',60)], [barracks,start(1,'Barracks',79),start(2,'Gateway',81)],
        [barracks,start(4,'Barracks',65)], [barracks,start(2,'Nexus',65)],
        [barracks,start(2,'Barracks',65)], [barracks,{...gateway,side:'opponent'}]
      ]) assert.deepEqual(timing(...starts), []);
      const pool = start(3,'SpawningPool',98);
      assert.equal(timing(barracks,{...gateway,second:84},pool)[0].gap,14);
      assert.deepEqual(timing(pool,gateway,barracks).map(p=>p.gap),[30]);
      assert.equal(timing(gateway,{...barracks,second:80})[0].gap,0);
      players[5].team = 1;
      assert.deepEqual(timing(barracks,gateway),[]);
    """.replace("MODULE", json.dumps(module))
    subprocess.run(["node", "--input-type=module", "--eval", script], cwd=ROOT, check=True)


def test_team_opening_context_requires_adjacent_personal_samples():
    from replay_intelligence import _team_practice_contract

    anchor = {"start_second": 220, "end_second": 290}
    before = {"second": 210, "workers": 16, "minerals": 940, "food_used": 28.5,
              "food_made": 30, "evidence_class": "observed_replay"}
    start = {**before, "second": 220, "workers": 15, "minerals": 1050, "food_used": 30}
    rows = [before, start, {**start, "second": 230, "minerals": 1500}]
    worker = "WORKER_CONTINUITY_STALL"
    def advice(code, samples):
        return _team_practice_contract(code, anchor, samples)["action"]

    assert "16 workers at 3:30 and 15 at 3:40" in advice(worker, rows)
    assert "940 minerals at 3:30 and 1,050 at 3:40" in advice("MINERAL_FLOAT_EXPOSURE", rows)
    assert "1.5 free supply at 3:30 and 0 at 3:40" in advice("SUPPLY_BLOCK_EXPOSURE", rows)
    fallback = advice(worker, [])
    for invalid in ([start], [before], [{**before, "second": 189}, start],
                    [before, {**start, "workers": None}], [{**before, "evidence_class": "demo"}, start],
                    [before, {**before, "second": 215, "workers": None}, start]):
        assert advice(worker, invalid) == fallback


def test_team_training_plan_requires_distinct_comparable_followups():
    module = (MASTER_INTEL / "routes" / "practice.js").resolve().as_uri()
    script = """
      import assert from 'node:assert/strict';
      import { teamTrainingPlan } from MODULE;
      const code = 'WORKER_CONTINUITY_STALL';
      const game = (day, seen) => ({
        targetDigest: String(day).repeat(64), sourceDigest: 'a'.repeat(64),
        targetPlayedAt: `2026-08-0${day}T12:00:00Z`, teamComparisonVersion: 1,
        focusCode: code, status: seen ? 'needs-report' : 'not-observed'
      });
      const a = game(1, true), b = game(2, true), c = game(3, false), d = game(4, false);
      const plan = rows => teamTrainingPlan(code, rows);
      const check = (rows, stage, streak) => {
        const result = plan(rows);
        assert.deepEqual([result.stage, result.streak], [stage, streak]);
      };
      check([], 'baseline', 0);
      check([a], 'repeat', 0);
      check([a,b], 'adapt', 0);
      check([c], 'confirm', 1);
      check([a,b,c], 'confirm', 1);
      check([c,b,a], 'confirm', 1);
      check([a,b,c,d], 'review', 2);
      check([c,d,game(5,false)], 'review', 2);
      check([c,d,game(5,true)], 'repeat', 0);
      check([c,{...c}], 'confirm', 1);
      check([c,{...d, targetDigest:c.targetDigest}], 'confirm', 1);
      const invalid = [
        {...d, focusCode:'MINERAL_FLOAT_EXPOSURE'}, {...d, status:'withheld'},
        {...d, teamComparisonVersion:0}, {...d, targetDigest:d.sourceDigest},
        {...d, targetDigest:''}, {...d, targetPlayedAt:'invalid'}
      ];
      for (const row of invalid) {
        check([row], 'baseline', 0);
        check([c,row], 'confirm', 1);
      }
      const tied = plan([c,{...d, targetPlayedAt:c.targetPlayedAt}]);
      assert.notEqual(tied.stage, 'review');
      assert.ok(tied.streak < 2);
    """.replace("MODULE", json.dumps(module))
    subprocess.run(["node", "--input-type=module", "--eval", script], cwd=ROOT, check=True)


@pytest.mark.parametrize("bank_games", [2, 3])
def test_team_plan_rechecks_two_games_before_suggesting_a_switch(local_client, tmp_path, bank_games):
    cases = []
    for day in range(1, 6):
        def samples(t):
            return {"minerals": 1200 if day > 5 - bank_games else 125,
                    "workers": 12 + t // 10 if day >= 4 else min(12 + t // 10, 34)}

        url = _selected_team_url(local_client, tmp_path, f"game-{day}", day, resources=samples)
        cases.append(local_client.get(url).get_json())

    script = """
      import assert from 'node:assert/strict';
      import {readFileSync} from 'node:fs';
      import {correctionDrill} from './static/master-intel/routes/replay.js';
      import {nextTeamFocus, teamTrainingPlan} from './static/master-intel/routes/practice.js';
      const {cases, bank} = JSON.parse(readFileSync(0, 'utf8'));
      const first = cases[0], last = cases.at(-1);
      const app = {api:{caseDetail: id => cases.find(c => c.manifest.case_id === id)}};
      const drill = correctionDrill(first.analysis, first.manifest.case_id, '2', first.learning, first.manifest);
      const rows = cases.slice(-2).map(c => ({
        teamComparisonVersion: 1, focusCode: drill.focusCode, status:'not-observed',
        sourceDigest: drill.sourceDigest, targetDigest: c.analysis.source.digest_sha256,
        targetCaseId: c.manifest.case_id, targetPlayedAt: c.analysis.replay.date, targetPlayerPid:'2'
      }));
      const plan = teamTrainingPlan(drill.focusCode, rows);
      const review = () => nextTeamFocus(app, drill, plan, last.manifest.case_id, last);
      const result = await review();
      assert.equal(result.caseId, bank === 3 ? last.manifest.case_id : undefined);
      assert.equal(drill.focusCode, 'WORKER_CONTINUITY_STALL');
      cases[3].selected_player_pid = '1';
      assert.equal(await review(), null);
    """
    subprocess.run(["node", "--input-type=module", "--eval", script], cwd=ROOT, check=True,
                   input=json.dumps({"cases": cases, "bank": bank_games}), text=True)


def test_team_practice_uses_recent_distinct_observations():
    module = (MASTER_INTEL / "routes" / "practice.js").resolve().as_uri()
    script = """
      import assert from 'node:assert/strict';
      import { teamPracticeAction } from MODULE;
      const worker = 'WORKER_CONTINUITY_STALL';
      const game = (id, seen) => ({
        targetDigest: id, sourceDigest: 'original', focusCode: worker, teamComparisonVersion: 1,
        status: seen ? 'needs-report' : 'not-observed', title: 'Latest', detail: '3:40 to 4:50'
      });
      const a = game('a', true), b = game('b', true), c = game('c', false), d = game('d', false);
      const next = rows => teamPracticeAction(worker, rows);
      assert.equal(next([]), null);
      assert.deepEqual(next([a, {...a}, {...b, status:'withheld'}, game('original', true)]),
        {title:'Latest', instruction:'3:40 to 4:50'});
      assert.match(next([a,b]).title, /2 of 2/);
      assert.match(next([a,b]).instruction, /worker losses/);
      const recovery = 'Worker loss at 3:30. Next recorded Probe command at 3:50.';
      assert.ok(next([a,{...b,recovery}]).instruction.includes(recovery));
      assert.ok(!next([{...a,recovery},b]).instruction.includes(recovery));
      assert.match(next([a,b,c]).instruction, /latest game/);
      assert.match(next([c,b]).instruction, /earlier game/);
      assert.match(next([a,b,c,d]).title, /1 of 3/);
      assert.match(next([c,d]).instruction, /keep or replace/);
      for (const [code, word] of [['SUPPLY_BLOCK_EXPOSURE', 'supply'], ['MINERAL_FLOAT_EXPOSURE', 'minerals']]) {
        const rows = [a,b].map(row => ({...row, focusCode:code}));
        assert.match(teamPracticeAction(code, rows).instruction, new RegExp(word));
        assert.equal(next(rows), null);
      }
    """.replace("MODULE", json.dumps(module))
    subprocess.run(["node", "--input-type=module", "--eval", script], cwd=ROOT, check=True)


def test_team_followup_matches_selected_sides_and_personal_windows(local_client, tmp_path):
    case = _team_case(tmp_path)
    url = f"/api/intel/cases/{case['id']}"
    assert local_client.post(f"{url}/player-selection", json={"player_pid": "2"}).status_code == 200
    source = local_client.get(url).get_json()
    module = (MASTER_INTEL / "routes" / "replay.js").resolve().as_uri()
    script = """
      import assert from 'node:assert/strict';
      import { readFileSync } from 'node:fs';
      import { correctionDrill, replayFollowup } from MODULE;
      const src = JSON.parse(readFileSync(0, 'utf8'));
      const drill = correctionDrill(src.analysis, src.manifest.case_id, 2, src.learning, src.manifest);
      const a = structuredClone(src.analysis), l = structuredClone(src.learning);
      a.replay.date = '2026-08-29T12:00:00Z';
      a.source.digest_sha256 = 'b'.repeat(64);
      a.players.reverse();
      for (const p of a.players) p.team = 3 - p.team;
      const me = a.players.find(p => p.pid === 2);
      me.pid = 7;
      l.selected_player_pid = '7';
      l.team_matchup = '3v3 ZZT vs ZPT';
      a.analysis_by_player[7] = a.analysis_by_player[2];
      delete a.analysis_by_player[2];
      const env = a.analysis_by_player[7].hard_data.fact_envelope;
      env.player.pid = 7;
      env.source.digest_sha256 = a.source.digest_sha256;
      const check = (origin = src) => replayFollowup(a, 'later', 7, l, drill, null, origin);
      const observation = l.current_first_five_signals.evaluations[drill.focusCode];
      observation.evidence_anchor.start_second = 180;
      observation.evidence_anchor.end_second = 240;
      assert.equal(check().status, 'needs-report');
      assert.match(check().detail, /3:40.*5:00.*3:00.*4:00/);
      a.analysis_by_player[7].opening_worker_deaths = [{second:160, owner_pid:7, unit_type:'Probe'}];
      a.analysis_by_player[7].opening_worker_events = [{second:180, owner_pid:7, unit_type:'Probe', kind:'born'}];
      assert.match(check().recovery, /2:40.*3:00/);
      assert.ok(check().detail.includes(check().recovery));
      for (const key of ['sourceMap', 'sourceRace', 'sourcePatch', 'sourcePlayedAt']) {
        const saved = drill[key];
        drill[key] = key === 'sourcePlayedAt' ? a.replay.date : 'changed';
        assert.equal(check().status, 'withheld');
        if (key === 'sourceMap') assert.match(check().detail, /changed.*Cohort LE/);
        drill[key] = saved;
      }
      assert.equal(check(null).status, 'withheld');
      assert.equal(check(null).action, 'source');
      assert.equal(check({...src, selected_player_pid: '3'}).status, 'withheld');
      const mode = a.replay.type;
      a.replay.type = '1v1';
      assert.equal(check().title, 'This drill needs a 3v3 replay');
      a.replay.type = mode;
      l.status = 'withheld';
      l.reason = 'Personal samples stop before 5:00.';
      assert.equal(check().detail, l.reason);
      l.status = 'calculated';
      me.name = 'Someone else';
      assert.equal(check().status, 'withheld');
      assert.equal(check().action, 'player');
      assert.match(check().detail, /Player 2.*Someone else/);
      me.name = 'Player 2';
      const ally = a.players.find(p => p.team === me.team && p.race === 'Terran');
      ally.race = 'Zerg';
      assert.equal(check().status, 'withheld');
      assert.match(check().detail, /PTZ vs TZZ.*PZZ vs TZZ/);
      ally.race = 'Terran';
      const opponent = a.players.find(p => p.team !== me.team && p.race === 'Zerg');
      opponent.race = 'Protoss';
      assert.equal(check().status, 'withheld');
      opponent.race = 'Zerg';
      delete observation.evidence_anchor;
      assert.equal(check().status, 'withheld');
      observation.signal_present = false;
      assert.equal(check().status, 'not-observed');
      observation.status = 'withheld';
      assert.equal(check().status, 'withheld');
      observation.status = 'calculated';
      a.source.digest_sha256 = env.source.digest_sha256 = drill.sourceDigest;
      assert.equal(check().status, 'withheld');
      assert.equal(check().title, 'Same replay as the original drill');
    """.replace("MODULE", json.dumps(module))
    subprocess.run(["node", "--input-type=module", "--eval", script], cwd=ROOT,
                   input=json.dumps(source), text=True, check=True)


def test_master_intel_shell_is_lazy_responsive_and_accessible():
    index = (STATIC / "index.html").read_text(encoding="utf-8")
    app_js = (MASTER_INTEL / "app.js").read_text(encoding="utf-8")
    css = (MASTER_INTEL / "base.css").read_text(encoding="utf-8")

    for route in ("home", "players", "player", "replay", "compare", "practice", "settings"):
        assert f'{route}:' in app_js
        assert (MASTER_INTEL / "routes" / f"{route}.js").is_file()
    assert "await import(descriptor.module)" in app_js
    assert "First-run setup" in index
    assert "Skip to content" in index
    assert 'aria-live="polite"' in index
    assert "heading.focus" in app_js
    assert "font-size: 18px" in css
    assert "overflow-x: hidden" in css
    assert "prefers-reduced-motion" in css
    assert "button:focus-visible" in css
    assert "@media (max-width:620px)" in css
    assert "@media (max-width:380px)" in css
    assert ".panel-head { min-width: 0; flex-direction: column; }" in css


def test_replay_autopsy_is_progressive_interactive_and_evidence_bounded():
    index = (STATIC / "index.html").read_text(encoding="utf-8")
    app_js = (MASTER_INTEL / "app.js").read_text(encoding="utf-8")
    api_js = (MASTER_INTEL / "lib" / "api.js").read_text(encoding="utf-8")
    replay_js = (MASTER_INTEL / "routes" / "replay.js").read_text(encoding="utf-8")
    css = (MASTER_INTEL / "base.css").read_text(encoding="utf-8")

    assert 'id="replayNav" hidden>Replay Autopsy' in index
    assert 'replayNav.hidden = route.name !== "replay"' in app_js
    assert 'captureStatus() { return request("/api/replay/capture/status")' in api_js
    assert 'captureReplayMoment(payload)' in api_js
    assert "Reconstruction ready now" in replay_js
    assert "Illustrative reconstruction until the local SC2 renderer returns actual replay frames" in replay_js
    assert "Causal claim withheld" in replay_js
    assert "Intent withheld" in replay_js
    assert 'type="range"' in replay_js
    assert 'id="autopsyReview"' in replay_js
    assert 'id="autopsyDrill"' in replay_js
    assert "void hydrateAutopsyFrames" in replay_js
    assert ".autopsy-layout" in css
    assert ".autopsy-evidence-track" in css
    assert "No supported evidence window" in replay_js
    assert "anchor.end_second <= 300" in replay_js
    assert 'dataset.captureSecond ||' not in replay_js
    for asset in ("replay-autopsy-pov.png", "replay-autopsy-truth.png", "replay-autopsy-outcome.png"):
        assert (MASTER_INTEL / "assets" / asset).is_file()


def test_two_explicitly_owned_cases_unlock_personal_recurrence(local_client, tmp_path: Path):
    first_replay = tmp_path / "first.SC2Replay"
    second_replay = tmp_path / "second.SC2Replay"
    future_replay = tmp_path / "future.SC2Replay"
    first_replay.write_bytes(b"owned-replay-one")
    second_replay.write_bytes(b"owned-replay-two")
    future_replay.write_bytes(b"owned-replay-future")
    first = create_or_update_case(first_replay, _owned_learning_analysis("2026-08-26T12:00:00Z"))
    second = create_or_update_case(second_replay, _owned_learning_analysis("2026-08-27T12:00:00Z"))
    future = create_or_update_case(future_replay, _owned_learning_analysis("2026-08-28T12:00:00Z"))

    for case in (first, second, future):
        response = local_client.post(
            f"/api/intel/cases/{case['id']}/player-selection", json={"player_pid": "1"}
        )
        assert response.status_code == 200

    detail = local_client.get(f"/api/intel/cases/{second['id']}").get_json()
    learning = detail["learning"]
    assert learning["selected_player_pid"] == "1"
    assert learning["compatible_cohort"]["compatible_prior_games"] == 1
    assert learning["recurring_first_five_signature"]["status"] == "calculated"
    assert learning["recurring_first_five_signature"]["signals"][0]["code"] == "SUPPLY_BLOCK_EXPOSURE"

    # Selecting the opponent for the prior replay replaces ownership rather than
    # allowing both sides of one game into the personal cohort.
    changed = local_client.post(
        f"/api/intel/cases/{first['id']}/player-selection", json={"player_pid": "2"}
    )
    assert changed.status_code == 200
    after_change = local_client.get(f"/api/intel/cases/{second['id']}").get_json()["learning"]
    assert after_change["compatible_cohort"]["compatible_prior_games"] == 0


def test_stale_player_selection_recovers_without_hiding_replay_facts(local_client, tmp_path: Path):
    replay = tmp_path / "stale-selection.SC2Replay"
    replay.write_bytes(b"stale-player-selection")
    case = create_or_update_case(replay, _owned_learning_analysis())
    selection_path = Path(case["workspace"]) / "player-selection.json"
    selection_path.write_text(json.dumps({
        "schema_version": "1.0",
        "case_id": case["id"],
        "selected_player_pid": "999",
        "authority": "player_report",
        "selected_at": "2026-08-28T00:00:00Z",
    }), encoding="utf-8")

    response = local_client.get(f"/api/intel/cases/{case['id']}")
    assert response.status_code == 200
    body = response.get_json()
    assert body["analysis"]["players"]
    assert body["selected_player_pid"] is None
    assert body["selection_authority"] == "withheld"
    assert body["selection_recovery_required"] is True
    assert body["learning"]["requires_player_selection"] is True


def test_comparison_and_practice_routes_do_not_fabricate_future_intelligence():
    compare = (MASTER_INTEL / "routes" / "compare.js").read_text(encoding="utf-8")
    replay = (MASTER_INTEL / "routes" / "replay.js").read_text(encoding="utf-8")
    practice = (MASTER_INTEL / "routes" / "practice.js").read_text(encoding="utf-8")

    assert "does not fabricate a performance comparison" in compare
    assert "current_first_five_signals" in replay
    assert "Active-drill replay follow-up" in replay
    assert "not proof of causality or durable improvement" in replay
    assert "same race, matchup, and compatible patch" in compare
    assert "Why this recommendation is bounded" in replay
    assert "master comparison" in replay
    assert "not calculated coaching diagnoses" in practice


def test_replay_followup_withholds_unknown_or_unevaluable_evidence():
    replay_module = (MASTER_INTEL / "routes" / "replay.js").resolve().as_uri()
    script = f"""
      import {{ replayFollowup }} from {json.dumps(replay_module)};
      const baseAnalysis = {{
        source: {{ evidence_class: "observed_replay" }},
        replay: {{ date: "2026-08-28T12:00:00Z" }},
        analysis_by_player: {{ "1": {{ matchup: "PvT", hard_data: {{ fact_envelope: {{ compatibility_fingerprint: {{ race: "Protoss", matchup: "PvT", patch: "5.0.16", map: "Cohort LE" }} }} }} }} }}
      }};
      const drill = {{ focusCode: "PRODUCTION_IDLE_EXPOSURE", sourceCaseId: "prior", sourceRace: "Protoss", sourceMatchup: "PvT", sourcePatch: "5.0.16", sourceMap: "Cohort LE", sourcePlayedAt: "2026-08-27T12:00:00Z" }};
      const learning = {{ current_first_five_signals: {{ status: "calculated", signals: [], evaluations: {{ PRODUCTION_IDLE_EXPOSURE: {{ status: "withheld", signal_present: null, reason: "Producer cycles unavailable." }} }} }} }};
      const unevaluable = replayFollowup(baseAnalysis, "current", "1", learning, drill);
      const unknownAnalysis = structuredClone(baseAnalysis);
      unknownAnalysis.analysis_by_player["1"].hard_data.fact_envelope.compatibility_fingerprint.map = "Unknown";
      const unknown = replayFollowup(unknownAnalysis, "current", "1", learning, drill);
      const olderAnalysis = structuredClone(baseAnalysis);
      olderAnalysis.replay.date = "2026-08-26T12:00:00Z";
      const older = replayFollowup(olderAnalysis, "current", "1", learning, drill);
      console.log(JSON.stringify({{ unevaluable, unknown, older }}));
    """
    result = subprocess.run(
        ["node", "--input-type=module", "--eval", script],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    values = json.loads(result.stdout)
    assert values["unevaluable"]["status"] == "withheld"
    assert values["unevaluable"]["title"] == "Follow-up evidence unavailable"
    assert values["unknown"]["status"] == "withheld"
    assert values["unknown"]["title"] == "Not a comparable follow-up"
    assert values["older"]["status"] == "withheld"
    assert values["older"]["title"] == "Not a later replay"


def test_replay_patch_fallbacks_feed_reference_and_drill_context():
    replay_module = (MASTER_INTEL / "routes" / "replay.js").resolve().as_uri()
    script = f"""
      import {{ correctionDrill, referenceReadiness, replayPatch }} from {json.dumps(replay_module)};
      const analysis = {{
        source: {{ evidence_class: "observed_replay" }},
        replay: {{ map: "Cohort LE", release: "5.0.16", date: "2026-08-27T12:00:00Z" }},
        players: [
          {{ pid: 1, name: "Local Player", race: "Protoss" }},
          {{ pid: 2, name: "Opponent", race: "Terran" }}
        ],
        analysis_by_player: {{
          "1": {{
            matchup: "PvT",
            hard_data: {{ fact_envelope: {{ compatibility_fingerprint: {{ race: "Protoss", matchup: "PvT", map: "Cohort LE" }} }} }}
          }}
        }}
      }};
      const learning = {{ one_priority_correction: {{
        code: "WORKER_CONTINUITY_STALL",
        status: "provisional",
        title: "Protect worker growth for five minutes",
        action: "Keep worker growth moving.",
        evidence_anchor: {{ status: "calculated", start_second: 90 }}
      }} }};
      const manifest = {{ digest_sha256: "digest", patch: "5.0.15" }};
      const drill = correctionDrill(analysis, "source", "1", learning, manifest);
      const reference = referenceReadiness(
        analysis,
        "1",
        [{{ player_id: "reference", display_name: "Reference", pack_title: "Pack", identity_label: "verified", race: "Protoss", coverage: {{ matchups: ["PvT"] }}, patch_coverage: ["5.0.16"] }}],
        {{ safe: (value) => String(value) }},
        manifest
      );
      console.log(JSON.stringify({{
        releasePatch: replayPatch(analysis, manifest),
        manifestPatch: replayPatch({{ replay: {{}} }}, manifest),
        drillPatch: drill.sourcePatch,
        referenceUsesRelease: reference.includes("5.0.16") && reference.includes("Patch: match")
      }}));
    """
    result = subprocess.run(
        ["node", "--input-type=module", "--eval", script],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    values = json.loads(result.stdout)
    assert values == {
        "releasePatch": "5.0.16",
        "manifestPatch": "5.0.15",
        "drillPatch": "5.0.16",
        "referenceUsesRelease": True,
    }


def test_supply_followup_does_not_infer_provider_timing_from_signal_absence():
    replay_module = (MASTER_INTEL / "routes" / "replay.js").resolve().as_uri()
    script = f"""
      import {{ replayFollowup }} from {json.dumps(replay_module)};
      const analysis = {{
        source: {{ evidence_class: "observed_replay" }},
        replay: {{ date: "2026-08-28T12:00:00Z", release: "5.0.16" }},
        analysis_by_player: {{ "1": {{ matchup: "PvT", hard_data: {{ fact_envelope: {{ compatibility_fingerprint: {{ race: "Protoss", matchup: "PvT", map: "Cohort LE" }} }} }} }} }}
      }};
      const drill = {{ focusCode: "SUPPLY_BLOCK_EXPOSURE", sourceCaseId: "prior", sourceRace: "Protoss", sourceMatchup: "PvT", sourcePatch: "5.0.16", sourceMap: "Cohort LE", sourcePlayedAt: "2026-08-27T12:00:00Z" }};
      const learning = {{ current_first_five_signals: {{ status: "calculated", evaluations: {{ SUPPLY_BLOCK_EXPOSURE: {{ status: "calculated", signal_present: false }} }} }} }};
      console.log(JSON.stringify(replayFollowup(analysis, "current", "1", learning, drill)));
    """
    result = subprocess.run(
        ["node", "--input-type=module", "--eval", script],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    value = json.loads(result.stdout)
    assert value["status"] == "not-observed"
    assert value["title"] == "Supply-block signal not observed"
    assert "does not prove when the next provider was started" in value["detail"]
    assert "criterion met" not in value["title"].lower()


def test_master_intel_uses_one_persistent_active_drill_as_the_continuation_object():
    app_js = (MASTER_INTEL / "app.js").read_text(encoding="utf-8")
    practice = (MASTER_INTEL / "routes" / "practice.js").read_text(encoding="utf-8")
    home = (MASTER_INTEL / "routes" / "home.js").read_text(encoding="utf-8")
    settings = (MASTER_INTEL / "routes" / "settings.js").read_text(encoding="utf-8")

    for phrase in (
        'ACTIVE_DRILL_KEY = "sc2-master-coach:active-drill:v1"',
        "ACTIVE_DRILL_SCHEMA_VERSION = 2",
        "function getActiveDrill()",
        "function setActiveDrill(candidate)",
        "function clearActiveDrill()",
        "sourceCaseId",
        "sourceEvidenceClass",
        "evidenceAnchorStatus",
        "referencePlayerId",
        "sourcePlayedAt",
        "function getPracticeHistory(drill = null)",
        "snapshot.focusCode !== focusCode",
        "snapshot.sourceCaseId !== drill.sourceCaseId",
        "snapshot.playerPid !== drill.playerPid",
        "snapshot.createdAt !== drill.createdAt",
        "function recordReplayFollowup(candidate)",
        'evaluatorSchema: "replay-followup-v2"',
    ):
        assert phrase in app_js

    for phrase in (
        "Practice command center",
        "Active drill",
        "Start guided execution",
        'href="/hud"',
        "Replay-to-master comparison",
        "route?.query?.get(\"replay\")",
        "route?.query?.get(\"reference\")",
        "Improvement continuity",
        "Latest focus report",
        "Inspect latest local session receipt",
        "Replay follow-up receipts are derived observations from demonstrably later comparable replays",
        "Inspect latest replay follow-up receipt",
        'id="practiceReplacements"',
        "Generic baseline · not replay-derived",
    ):
        assert phrase in practice

    assert "Continue improvement" in home
    assert 'uiPreferenceKeys = ["sc2-master-coach:v110-hud:v1"' in settings
    assert "progression, history, interrupted sessions" in settings


def test_practice_decisions_survive_reload_and_count_only_distinct_finished_sessions():
    app_module = (MASTER_INTEL / "app.js").resolve().as_uri()
    script = f"""
      import assert from 'node:assert/strict';
      const values = new Map();
      let writable = true;
      globalThis.localStorage = {{
        getItem: (key) => values.get(key) ?? null,
        setItem(key, value) {{ if (!writable) throw Error('quota'); values.set(key, value); }},
      }};
      globalThis.document = {{ getElementById: () => ({{ addEventListener() {{}} }}), addEventListener() {{}} }};
      globalThis.window = {{ addEventListener() {{}} }};
      globalThis.fetch = () => new Promise(() => {{}});
      const url = {json.dumps(app_module)};
      await import(url);
      let app = window.MasterIntel;
      const candidate = {{ id: 'opening', title: 'Opening', target: 'One checkpoint', why: 'Baseline',
        source: 'Player choice', measure: 'One report', scenario: 'Practice', evidenceStatus: 'withheld', type: 'baseline_collection' }};
      const first = app.setActiveDrill(candidate);
      assert.equal(app.getPracticeDecision(), null);
      app.keepActiveDrill(first);
      await import(url + '?reload');
      app = window.MasterIntel;
      assert.equal(app.getPracticeDecision().action, 'kept');
      assert.deepEqual(app.getActiveDrill(), first);
      const receipt = {{ schemaVersion: 1, id: 'session-1', drill: first, reason: 'player_ended',
        startedAt: '2026-12-07T01:00:00Z', endedAt: '2026-12-07T01:10:00Z' }};
      localStorage.setItem(app.sessionReceiptsKey, JSON.stringify([receipt, receipt, {{ ...receipt, id: 'interrupted', reason: 'paused' }},
        {{ ...receipt, id: 'malformed', endedAt: 'invalid' }}]));
      assert.equal(app.getPracticeHistory(first).receipts.length, 1);
      writable = false;
      assert.throws(() => app.setActiveDrill({{ ...candidate, id: 'other' }}), /could not be saved/);
      assert.equal(app.getPracticeDecision().action, 'kept');
      assert.deepEqual(app.getActiveDrill(), first);
      writable = true;
      const next = app.setActiveDrill({{ ...candidate, id: 'other', title: 'Other' }});
      assert.equal(app.getPracticeDecision().action, 'replaced');
      assert.equal(app.getPracticeDecision().previousTitle, 'Opening');
      assert.throws(() => app.keepActiveDrill(first), /target changed/);
      assert.equal(app.getPracticeHistory(next).receipts.length, 0);
      localStorage.setItem(app.sessionReceiptsKey, '{{}}');
      assert.equal(app.getPracticeHistory(next).receiptsAvailable, false);
      const followup = {{ id: 'follow-1', sourceCaseId: 'source', targetCaseId: 'later', sourcePlayerPid: '1',
        targetPlayerPid: '2', focusCode: 'WORKER_CONTINUITY_STALL', drillCreatedAt: first.createdAt,
        sourcePlayedAt: '2026-12-04T01:00:00Z', targetPlayedAt: '2026-12-06T01:00:00Z', status: 'met' }};
      assert.equal(app.recordReplayFollowup({{ ...followup, targetCaseId: 'source' }}), null);
      assert.ok(app.recordReplayFollowup(followup));
      assert.ok(app.recordReplayFollowup({{ ...followup, id: 'follow-2', targetPlayerPid: '1' }}));
      assert.ok(app.recordReplayFollowup({{ ...followup, id: 'earlier-review', targetCaseId: 'earlier', targetPlayedAt: '2026-12-05T01:00:00Z' }}));
      assert.deepEqual(app.getPracticeHistory().replayFollowups.map(row => row.targetCaseId), ['earlier', 'later']);
      const team = {{ sourceMatchup: '3v3 TPZ vs ZZZ', sourceDigest: 'abc', sourceCaseId: 'source' }};
      assert.equal(app.getPracticeHistory(team).replayFollowups.length, 0);
      const revised = {{ ...followup, teamComparisonVersion: 1, sourceDigest: 'abc', status: 'needs-report' }};
      assert.equal(app.recordReplayFollowup(revised).status, 'needs-report');
      assert.equal(app.getPracticeHistory(team).replayFollowups.length, 0);
      app.rememberReplayPlayer('source', 1);
      app.rememberReplayPlayer('later', 2);
      assert.equal(app.getPracticeHistory(team).replayFollowups.length, 1);
      assert.equal(app.getPracticeHistory({{...team, sourceDigest: 'different'}}).replayFollowups.length, 0);
      const select = (source, later) => {{
        app.rememberReplayPlayer('source', source);
        app.rememberReplayPlayer('later', later);
      }};
      select('1', '3');
      assert.equal(app.getPracticeHistory(team).replayFollowups.length, 0);
      select('4', '2');
      await import(url + '?switched');
      app = window.MasterIntel;
      assert.equal(app.getPracticeHistory(team).replayFollowups.length, 0);
      select('1', '2');
      assert.deepEqual(app.getPracticeHistory(team).replayFollowups.map(row => row.status), ['needs-report']);
      app.rememberReplayPlayer('source', null);
      assert.equal(app.getPracticeHistory(team).replayFollowups.length, 0);
    """
    subprocess.run(["node", "--input-type=module", "--eval", script], cwd=ROOT, check=True)


def test_compare_is_contextual_while_the_compatibility_route_remains_reachable():
    index = (STATIC / "index.html").read_text(encoding="utf-8")
    app_js = (MASTER_INTEL / "app.js").read_text(encoding="utf-8")
    replay = (MASTER_INTEL / "routes" / "replay.js").read_text(encoding="utf-8")
    player = (MASTER_INTEL / "routes" / "player.js").read_text(encoding="utf-8")

    assert 'data-route="compare"' not in index
    assert 'compare: { module: "./routes/compare.js"' in app_js
    for phrase in (
        "Contextual reference gate",
        "Reference readiness",
        "raceMatch",
        "matchupMatch",
        "patchMatch",
        "calculated comparison is still withheld",
        "Basic context match",
        "Map, five-minute evidence coverage, provenance-backed calculations",
    ):
        assert phrase in replay
    assert "duration bucket" not in replay
    assert "#/practice?reference=" in player


def test_replay_route_separates_normalized_facts_from_withheld_causality():
    replay = (MASTER_INTEL / "routes" / "replay.js").read_text(encoding="utf-8")
    for phrase in (
        "Normalized hard data",
        "derived exposure, not presumed waste",
        "producer-cycle facts unavailable",
        "Not a master-reference divergence claim",
        "Withheld when unsupported",
        "exact queued-unit delay",
        "Information before commitments",
        "Attention-debt proxy",
        "Repeated phase signatures",
        "Decision quality versus outcome",
        "No hindsight verdict",
        "Personal macro fingerprint",
        "Opponent behavior fingerprint",
        "Intent is not inferred",
        "Compatible cohort",
        "Recurring first-five signature",
        "One priority correction",
    ):
        assert phrase in replay


def test_replay_personal_coaching_requires_explicit_player_identity_and_feeds_practice():
    app_js = (MASTER_INTEL / "app.js").read_text(encoding="utf-8")
    api_js = (MASTER_INTEL / "lib" / "api.js").read_text(encoding="utf-8")
    home = (MASTER_INTEL / "routes" / "home.js").read_text(encoding="utf-8")
    replay = (MASTER_INTEL / "routes" / "replay.js").read_text(encoding="utf-8")
    practice = (MASTER_INTEL / "routes" / "practice.js").read_text(encoding="utf-8")

    assert 'REPLAY_PLAYER_KEY = "sc2-master-coach:replay-player:v1"' in app_js
    assert "function getReplayPlayer(caseId)" in app_js
    assert "function setReplayPlayer(caseId, playerPid)" in app_js
    assert "player_pid=" in api_js
    assert "Which player are you?" in replay
    assert "The app will not silently turn the first player record into personal advice." in replay
    assert "CORRECTION_DRILLS" in practice
    assert "one_priority_correction" in practice
    assert "Review or replace this target" in practice
    assert "distinctMetReplayFollowups" in practice
    assert "Analysis horizon" in practice
    assert 'type: "execution_drill"' in practice
    assert 'evidenceClass !== "observed_replay"' in practice
    assert 'correction.status === "provisional"' in practice
    assert 'correction.evidence_anchor?.status === "calculated"' in practice
    assert 'evidenceClass !== "observed_replay"' in replay
    assert 'correction.status !== "provisional"' in replay
    assert 'correction.evidence_anchor?.status !== "calculated"' in replay
    assert "Synthetic demo · tutorial authority only" in replay
    assert "Synthetic tutorial cannot create personal coaching" in practice
    assert "Explore the tutorial boundary" in home
    assert "Synthetic tutorial" in home
    assert "Observed replay" in home
    assert 'normalized.evidenceAnchorStatus === "calculated"' in app_js
    assert "if (envelope.session.drill && !normalizeDrill(envelope.session.drill)) return null" in app_js


def test_replay_report_is_decision_first_and_keeps_expert_evidence_reachable():
    replay = (MASTER_INTEL / "routes" / "replay.js").read_text(encoding="utf-8")
    css = (MASTER_INTEL / "base.css").read_text(encoding="utf-8")
    for phrase in (
        "Your next practice target",
        "Use this practice target",
        "evidence_anchor",
        "replay evidence",
        "Why this recommendation is bounded",
        "Replay identity",
    ):
        assert phrase in replay
    assert "app.setActiveDrill(drill)" in replay
    assert "Automatic improvement verification is not implemented" in replay
    assert "Three-moment debrief status" not in replay
    assert ".replay-disclosure" in css
    assert ".summary-grid.replay-summary" in css


def test_home_primary_actions_match_the_canonical_improvement_loop():
    home = (MASTER_INTEL / "routes" / "home.js").read_text(encoding="utf-8")
    for phrase in (
        "Review one replay",
        "Choose one practice target",
        "Run Guided Execution",
        "Optional reference tools",
        "Reference records are context only",
    ):
        assert phrase in home
    assert home.index("Review one replay") < home.index("Choose one practice target") < home.index("Run Guided Execution")
    assert '<details class="panel reference-library-disclosure">' in home


def test_support_report_is_actionable_and_excludes_sensitive_local_data(local_client, tmp_path: Path):
    sentinel = "private-user-sentinel"
    replay = tmp_path / f"{sentinel}.SC2Replay"
    replay.write_bytes(b"local-replay-fixture")
    create_or_update_case(replay, {
        "replay": {"map": sentinel, "duration": 60, "game_version": "5.0.16b"},
        "players": [{"pid": 1, "name": sentinel, "play_race": "Protoss"}],
        "analysis_by_player": {"1": {"matchup": "PvT"}},
    })
    local_client.post(
        "/api/intel/player-packs/import",
        data={"pack": (BytesIO(json.dumps(_pack()).encode("utf-8")), "reference.json")},
        content_type="multipart/form-data",
    )

    response = local_client.get("/api/intel/support-report")
    assert response.status_code == 200
    report = response.get_json()
    serialized = json.dumps(report)
    assert report["schema_version"] == "1.0"
    assert report["application"]["offline_only"] is True
    assert report["core"]["replay_storage"]["case_count"] == 1
    assert report["core"]["player_library"]["player_count"] == 1
    assert report["privacy"] == {
        "filesystem_paths_included": False,
        "raw_audio_included": False,
        "replay_or_player_identity_included": False,
    }
    assert sentinel not in serialized
    assert str(tmp_path) not in serialized
    assert "workspace" not in serialized
    assert "model_path" not in serialized


def test_support_report_does_not_call_unwritable_storage_ready(local_client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        master_intel,
        "_storage_write_status",
        lambda root: "unavailable" if root == master_intel.workspace_root() else "ready",
    )

    report = local_client.get("/api/intel/support-report").get_json()

    assert report["core"]["replay_storage"]["status"] == "unavailable"
    assert report["core"]["player_library"]["status"] == "ready"


def test_storage_open_accepts_only_allowlisted_roots(local_client, monkeypatch: pytest.MonkeyPatch):
    opened: list[list[str]] = []
    if master_intel.os.name == "nt":
        monkeypatch.setattr(
            master_intel.os,
            "startfile",
            lambda path: opened.append(["startfile", path]),
        )
        expected_opener = "startfile"
    else:
        monkeypatch.setattr(master_intel.subprocess, "Popen", lambda command: opened.append(command))
        expected_opener = "open" if master_intel.sys.platform == "darwin" else "xdg-open"

    for target in ("replays", "application"):
        response = local_client.post("/api/intel/storage/open", json={"target": target})
        assert response.status_code == 200
        assert response.get_json() == {"ok": True, "target": target}
    assert len(opened) == 2
    assert all(command[0] == expected_opener for command in opened)

    for target in ("../../", "/tmp", "unknown", None):
        response = local_client.post("/api/intel/storage/open", json={"target": target})
        assert response.status_code == 400
    assert len(opened) == 2


def test_master_intel_distinguishes_unavailable_from_confirmed_empty_and_exposes_recovery():
    app_js = (MASTER_INTEL / "app.js").read_text(encoding="utf-8")
    home = (MASTER_INTEL / "routes" / "home.js").read_text(encoding="utf-8")
    practice = (MASTER_INTEL / "routes" / "practice.js").read_text(encoding="utf-8")
    settings = (MASTER_INTEL / "routes" / "settings.js").read_text(encoding="utf-8")
    api_js = (MASTER_INTEL / "lib" / "api.js").read_text(encoding="utf-8")

    for phrase in (
        'phase: "idle", hasValue: false',
        'phase: "loading"',
        'phase: "ready", hasValue: true',
        'phase: "error"',
        "unavailable — not empty",
        "function resourceIssueMarkup(names)",
        "Retry local data",
    ):
        assert phrase in app_js
    assert "Replay library unavailable — not empty." in home
    assert "No replay-derived drill was generated" in practice
    assert "Report the first plan checkpoint" in practice
    assert "rerenderWithFocus" in practice
    assert 'target.focus({ preventScroll: true })' in practice
    assert "supportReport()" in api_js
    assert "openStorage(target)" in api_js
    for phrase in (
        "System check and support",
        "Download support report",
        "Open replay library",
        "Open app data",
        "Automated restore has not been verified",
        "Remove from library",
        "interrupted sessions, and receipts",
        "publisher authenticity is not verified",
        "const report = await app.api.supportReport()",
    ):
        assert phrase in settings
