import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";

const values = new Map();
globalThis.localStorage = {
  getItem: key => values.get(key) ?? null,
  setItem: (key, value) => values.set(key, value),
  removeItem: key => values.delete(key),
};
globalThis.document = { getElementById: () => ({ addEventListener() {} }), addEventListener() {} };
globalThis.window = { addEventListener() {} };
globalThis.fetch = () => new Promise(() => {});
await import("../../static/master-intel/app.js");
const app = window.MasterIntel;
const cue = { second: 28.5, action: "Check for a Pylon before supply fills." };
const drill = {
  id: "supply", title: "Opening", source: "Replay", why: "Supply",
  target: "Check supply", measure: "One report", scenario: "Practice",
  evidenceStatus: "provisional", evidenceAnchorStatus: "calculated",
  sourceEvidenceClass: "observed_replay", type: "execution_drill",
  sourceDigest: "a".repeat(64), sourceCaseId: "case-a", playerPid: "2",
  sourceRace: "Protoss", sourceMatchup: "PvT", focusCode: "SUPPLY_BLOCK_EXPOSURE",
  lessonReminder: cue,
};

// Drive the existing HUD closure with its real storage and clock readers.
// Only the DOM mount is replaced. No engine or in-game input is required.
function hud() {
  const node = { textContent: "", dataset: {} };
  const context = {
    performance, localStorage,
    document: { getElementById: id => id === "v110LessonReminder" ? node : null },
    window: {
      SC2StrategyCompilerData: {}, SC2StrategyEngine: {}, SC2TeamComposerData: {},
      SC2PlanLibrary: {}, SC2LiveCheckpoints: {}, SC2CoachProgression: {},
    },
  };
  const script = readFileSync(new URL("../../static/v110-hud.js", import.meta.url), "utf8");
  runInNewContext(script.replace("  mount();", `
    sessionDrill=activeDrill();
    window.preview=briefReminder(sessionDrill);
    window.at=(second, {race="Protoss", sync=true, status="continue", permission="OPEN"}={})=>{
      state.self=race;
      timerSeconds=second;
      timerSynced=sync;
      updateLessonReminder({status,permission});
      return $("v110LessonReminder").textContent;
    };
  `), context);
  return context.window;
}

test("a saved replay cue follows the synchronized build clock without overriding tactical calls", () => {
  values.clear();
  localStorage.setItem("sc2-master-coach:v110-hud:v1", JSON.stringify({self:"Zerg"}));
  const saved = app.setActiveDrill(drill);
  assert.equal(app.getActiveDrill().lessonReminder.second, cue.second);
  const { preview, at } = hud();
  assert.match(preview, /0:28\.5 .*Check for a Pylon/);
  assert.equal(at(28.49), "");
  assert.ok(at(28.5).endsWith(cue.action));
  assert.equal(at(29, { sync:false }), "");
  assert.equal(at(29, { race:"Terran" }), "");
  assert.equal(at(29, { status:"hold", permission:"HOLD" }), "");
  assert.equal(at(29, { status:"modify" }), "");
  assert.ok(at(38.49).endsWith(cue.action));
  assert.equal(at(38.5), "");
  assert.deepEqual(app.getActiveDrill(), saved);
});

test("wrong player, replaced target or altered reminder binding cannot leak a cue", () => {
  values.clear();
  const saved = app.setActiveDrill(drill);
  const { at } = hud();
  app.rememberReplayPlayer(drill.sourceCaseId, "1");
  assert.equal(at(29), "");
  assert.equal(app.getActiveDrill().lessonReminder, undefined);
  app.rememberReplayPlayer(drill.sourceCaseId, "2");
  assert.ok(at(30).endsWith(cue.action));
  app.setActiveDrill({...drill, sourceCaseId:"case-b"});
  assert.equal(at(31), "");
  for (const patch of [{playerPid:"1"}, {sourceRace:"Zerg"}, {sourceDigest:"b".repeat(64)}, {sourceCaseId:"case-b"}]) {
    const altered = {...saved, ...patch};
    localStorage.setItem(app.activeDrillKey, JSON.stringify({schemaVersion:2, drill:altered}));
    assert.equal(app.getActiveDrill().lessonReminder, undefined);
    assert.equal(hud().preview, "");
  }
});

test("malformed cues and team review never alter a playable target or emit a live prompt", () => {
  values.clear();
  for (const patch of [{second:-1}, {second:NaN}, {second:"28"}, {action:" "}, {action:"x".repeat(161)}, {action:"a\nb"}]) {
    const saved = app.setActiveDrill({...drill, lessonReminder:{...cue,...patch}});
    assert.equal(saved.lessonReminder, undefined);
    assert.equal(saved.title, drill.title);
    assert.equal(hud().at(29), "");
  }
  assert.equal(app.setActiveDrill({...drill, sourceMatchup:"3v3"}).lessonReminder, undefined);
  assert.equal(hud().at(29), "");
});
