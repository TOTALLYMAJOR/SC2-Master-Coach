import assert from "node:assert/strict";
import test from "node:test";
import { correctionDrill, replayFollowup, render as replay } from "../../static/master-intel/routes/replay.js";
import { render as practice } from "../../static/master-intel/routes/practice.js";
import { render as performance } from "../../static/master-intel/routes/performance.js";

const code = "SUPPLY_BLOCK_EXPOSURE";
function game(id, pid, start) {
  const digest = id === "source" ? "a".repeat(64) : "b".repeat(64);
  const date = id === "source" ? "2026-01-01T10:00:00Z" : "2026-01-02T11:00:00Z";
  const fp = {game_mode: "1v1", matchup: "PvT", race: "Protoss", patch: "5.0.16", map: "Fixture LE"};
  const facts = {player:{pid, race:fp.race}, source:{digest_sha256:digest}, compatibility_fingerprint:fp};
  const anchor = {status:"calculated", signal_code:code, start_second:start, end_second:start+12};
  const evaluation = {status:"calculated", signal_present:start !== null};
  const anchors = start === null ? {} : {[code]:anchor};
  return {
    selected_player_pid:String(pid), selection_authority:"player_report",
    manifest:{case_id:id, digest_sha256:digest},
    analysis:{
      source:{evidence_class:"observed_replay", digest_sha256:digest},
      replay:{date, map:fp.map, type:"1v1"},
      players:[{pid, name:"Fixture", race:fp.race, team:1}, {pid:3-pid, name:"Other", race:"Terran", team:2}],
      analysis_by_player:{[pid]:{hard_data:{fact_envelope:facts}}},
    },
    learning:{
      status:"calculated", source_evidence_class:"observed_replay", selected_player_pid:String(pid),
      one_priority_correction:id === "source"
        ? {code, status:"provisional", action:"Check supply", evidence_anchor:anchor}
        : {code:"MINERAL_FLOAT_EXPOSURE", status:"withheld"},
      current_first_five_signals:{status:"calculated", anchors, evaluations:{[code]:evaluation}, coverage_by_signal:{[code]:{status:"complete"}}},
    },
  };
}

function pair(start = 80) {
  const source = game("source", 1, 40);
  const later = game("later", 2, start);
  const drill = {...correctionDrill(source.analysis, "source", "1", source.learning, source.manifest),
    lessonReminder:{second:28.5, action:"Check for a Pylon."}, createdAt:"2026-01-01T15:00:00Z"};
  const check = () => replayFollowup(later.analysis, "later", later.selected_player_pid, later.learning,
    drill, later.manifest, source, later.selection_authority);
  return {source, later, drill, check};
}

test("compare the saved signal with a changed player slot and a different top correction", () => {
  for (const [time, title, change] of [[80, "1:20", "40 seconds later"], [20, "0:20", "20 seconds earlier"],
    [40, "0:40", "unchanged"], [null, "none", "No qualifying window"]]) {
    const result = pair(time).check();
    assert.equal(result.title, "Supply block · 0:40 → " + title);
    assert.ok(result.detail.includes(change));
    assert.match(result.detail, /tracker time/);
    assert.doesNotMatch(result.title, /improved|better|met/i);
  }
  const p = pair();
  p.drill.createdAt = "2026-02-01T10:00:00Z";
  assert.match(p.check().detail, /baseline/);
});

test("SC2 timestamps without offsets follow the same UTC chronology as the case API", () => {
  const p = pair();
  p.source.analysis.replay.date = p.drill.sourcePlayedAt = "2026-01-01 10:00:00";
  p.later.analysis.replay.date = "2026-01-01T12:00:00+02:00";
  assert.equal(p.check().status, "withheld");
  p.later.analysis.replay.date = "2026-01-01T12:00:10+02:00";
  assert.equal(p.check().status, "needs-report");
  for (const invalid of ["2026-02-30 10:00:00", "2026", "2026-02-02", "2026-02-01 25:00:00"]) {
    p.later.analysis.replay.date = invalid;
    assert.equal(p.check().status, "withheld", invalid);
  }
});

test("reject missing selections, ambiguous names, non-duels, mismatched cases and incomplete measurements", () => {
  const invalid = [
    p => p.source.selection_authority = "withheld",
    p => p.later.selection_authority = "withheld",
    p => p.source.selected_player_pid = "2",
    p => p.later.learning.selected_player_pid = "1",
    p => p.later.analysis.players[0].name = "Different",
    p => p.later.analysis.players[1].name = "Fixture",
    p => p.later.analysis.players[1].team = 1,
    p => p.later.analysis.replay.type = "2v2",
    p => p.later.analysis.players[1].race = "Zerg",
    p => p.later.analysis.source.evidence_class = "synthetic_demo",
    p => p.source.analysis.source.evidence_class = "synthetic_demo",
    p => p.later.manifest.case_id = "wrong",
    p => p.later.manifest.digest_sha256 = p.source.manifest.digest_sha256,
    p => p.source.analysis.analysis_by_player[1].hard_data.fact_envelope.player.pid = 2,
    p => p.later.analysis.replay.date = p.source.analysis.replay.date,
    p => p.later.analysis.replay.date = "",
    p => p.drill.sourcePlayedAt = "2025-01-01T00:00:00Z",
    p => p.drill.sourceDigest = null,
    p => p.drill.sourceMap = "different",
    p => p.drill.sourcePatch = "unknown",
    p => p.drill.evidenceAnchorSecond = 23,
    p => p.later.learning.current_first_five_signals.coverage_by_signal[code].status = "withheld",
    p => p.later.learning.current_first_five_signals.status = "withheld",
    p => p.later.learning.current_first_five_signals.anchors[code].signal_code = "other",
    p => p.later.learning.current_first_five_signals.anchors[code].start_second = 300,
    p => delete p.later.learning.current_first_five_signals.anchors[code],
  ];
  for (const change of invalid) {
    const p = pair();
    change(p);
    assert.equal(p.check().status, "withheld", String(change));
  }
  const missing = pair(null);
  delete missing.later.learning.current_first_five_signals.coverage_by_signal;
  assert.equal(missing.check().status, "withheld");
});

// Start a fresh app module against one isolated browser store. No files,
// service, authentication or game installation are required.
async function profile(cases, storage, key) {
  globalThis.localStorage = {
    getItem: k => storage.get(k) ?? null,
    setItem: (k, v) => storage.set(k, v),
    removeItem: k => storage.delete(k),
  };
  globalThis.document = {getElementById:() => ({addEventListener(){}}), addEventListener(){}};
  globalThis.window = {addEventListener(){}};
  globalThis.fetch = () => new Promise(() => {});
  await import("../../static/master-intel/app.js?profile=" + key);
  const app = window.MasterIntel;
  app.api = {caseDetail:async id => {
    if (!cases[id]) throw Error("missing");
    return cases[id];
  }};
  app.refreshSummary = async () => {};
  app.resourceUnavailable = () => false;
  app.resourceIssueMarkup = () => "";
  app.wireResourceRetry = () => {};
  app.state.recent = [{case_id:"later"}];
  return app;
}

async function page(app, render, query = "") {
  const root = {innerHTML:"", querySelector:() => ({addEventListener(){}}), querySelectorAll:() => []};
  const route = app.state.activeRoute = {params:["later"], query:new URLSearchParams(query)};
  await render({root, app, route});
  return root.innerHTML;
}

test("record once when Video opens, reload and revalidate both selected cases in Practice and Performance", async () => {
  const p = pair();
  const storage = new Map();
  const app = await profile(p, storage, "first");
  const saved = app.setActiveDrill(p.drill);
  assert.match(await page(app, practice), /Supply block at 0:40 tracker time/);
  const route = app.state.activeRoute = {params:["later"]};
  for (let n = 0; n < 2; n++) {
    let mounted;
    await replay({root:{}, app, route, lesson:context => { mounted = context; }});
    assert.equal(mounted.focusCheck.title, "Supply block · 0:40 → 1:20");
  }
  const rows = app.getPracticeHistory(saved).replayFollowups;
  assert.equal(rows.length, 1);
  assert.equal(rows[0].outcomeAuthority, "single_observation_not_improvement_proof");
  const reloaded = await profile(p, storage, "reload");
  assert.deepEqual(reloaded.getActiveDrill(), saved);
  for (const render of [practice, performance]) {
    const html = await page(reloaded, render);
    assert.match(html, /Supply block · 0:40 → 1:20/);
    assert.match(html, /40 seconds later/);
    assert.doesNotMatch(html, /Replay criterion met/);
  }
  p.later.analysis.players[0].name = "Someone else";
  assert.match(await page(reloaded, performance), /Check your player/);
  assert.doesNotMatch(await page(reloaded, practice), /0:40 → 1:20/);
  p.source.selected_player_pid = "2";
  assert.match(await page(reloaded, practice), /Check the original lesson/);
  assert.doesNotMatch(await page(reloaded, performance), /0:40 → 1:20/);
  assert.deepEqual(reloaded.getActiveDrill(), saved);
});

test("excluded and unavailable games explain why and never replace the focus", async () => {
  const p = pair();
  const app = await profile(p, new Map(), "excluded");
  const saved = app.setActiveDrill(p.drill);
  p.later.analysis.analysis_by_player[2].hard_data.fact_envelope.compatibility_fingerprint.map = "Other map";
  let check;
  await replay({root:{}, app, route:{params:["later"]}, lesson:context => { check = context.focusCheck; }});
  assert.equal(check.status, "withheld");
  assert.match(await page(app, practice, "replay=later"), /Different or missing map/);
  assert.match(await page(app, performance, "replay=later"), /Different or missing map/);
  delete p.later;
  assert.match(await page(app, performance, "replay=later"), /Replay check unavailable/);
  assert.equal(app.getPracticeHistory(saved).replayFollowups.length, 0);
  assert.deepEqual(app.getActiveDrill(), saved);
});

test("other measured focuses use their own saved window and absent signal gates", () => {
  for (const [other, expected] of [["MINERAL_FLOAT_EXPOSURE","Bank of 1,000+ minerals"],
    ["WORKER_CONTINUITY_STALL","Worker count plateau"],["PRODUCTION_IDLE_EXPOSURE","Production gap"]]) {
    const p = pair();
    p.drill.focusCode = other;
    for (const {learning} of [p.source,p.later]) {
      const signals = learning.current_first_five_signals;
      for (const k of ["anchors","evaluations","coverage_by_signal"]) signals[k][other] = structuredClone(signals[k][code]);
      signals.anchors[other].signal_code = other;
    }
    p.later.learning.current_first_five_signals.anchors[other].start_second = 70;
    assert.equal(p.check().title, expected + " · 0:40 → 1:10");
    delete p.later.learning.current_first_five_signals.anchors[other];
    assert.equal(p.check().status,"withheld");
    p.later.learning.current_first_five_signals.evaluations[other].signal_present = false;
    assert.equal(p.check().title, expected + " · 0:40 → none");
  }
});

test("a duplicate replay digest and an uncorroborated receipt never assert improvement", async () => {
  const p = pair();
  const storage = new Map();
  const app = await profile(p, storage, "tamper");
  const saved = app.setActiveDrill(p.drill);
  await replay({app,route:{params:["later"]},root:{},lesson:() => {}});
  const records = JSON.parse(storage.get(app.replayFollowupReceiptsKey));
  records[0].title = "This forged receipt asserts improvement.";
  records[0].detail = "Other forged result.";
  records[0].status = "met";
  storage.set(app.replayFollowupReceiptsKey,JSON.stringify(records));
  assert.doesNotMatch(await page(app,practice), /forged/);
  records[0].targetDigest = "c".repeat(64);
  storage.set(app.replayFollowupReceiptsKey,JSON.stringify(records));
  assert.match(await page(app,performance), /Saved comparison changed/);
  p.later.manifest.digest_sha256 = p.source.manifest.digest_sha256;
  p.later.analysis.source.digest_sha256 = p.source.manifest.digest_sha256;
  p.later.analysis.analysis_by_player[2].hard_data.fact_envelope.source.digest_sha256 = p.source.manifest.digest_sha256;
  assert.equal(p.check().title,"Same replay");
  assert.deepEqual(app.getActiveDrill(), saved);
});
