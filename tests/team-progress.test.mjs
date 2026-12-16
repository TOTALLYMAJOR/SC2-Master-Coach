import test from "node:test";
import assert from "node:assert/strict";
import { summarizeProgress, weeklyPlan } from "../static/master-intel/routes/team-progress.js";

const player = "silver comet";
const games = Array.from({length: 7}, (_, i) => ({
  digest: String(i + 1).repeat(64), case_id: `game-${i}`,
  played_at: new Date(Date.UTC(2026, 7, i + 1)).toISOString(),
  signals: {}, teamwork: {}, teamwork_eligible: []
}));

function track(i, answer, code = "isolated") {
  const {case_id: caseId, digest, played_at} = games[i];
  return {
    caseId, digest, played_at, player,
    objective: {domain: "teamwork", code, title: code, action: "Regroup", measure: "Together?", reason: "Review"},
    results: answer ? {[games[i+1].digest]: answer} : {}
  };
}

test("only a matching player, replay and immediate follow-up can score", () => {
  const rows = [
    {...track(0, "yes"), player: "another player"},
    {...track(1, "yes"), digest: "f".repeat(64)},
    {...track(2, "yes"), caseId: "another case"},
    {...track(3, "yes"), played_at: games[2].played_at},
    {...track(4), results: {[games[6].digest]: "yes"}},
    track(6)
  ];
  const report = summarizeProgress(games, rows, player);
  assert.equal(report.entries.length, 1);
  assert.equal(report.unknown, 1);
  assert.equal(report.rate, null);
});

test("report completion uses answered games only, never replay cues", () => {
  const rows = ["yes", "no", "yes", "unsure", undefined].map((a,i) => track(i,a));
  const report = summarizeProgress(games, rows, player);
  assert.deepEqual([report.completed, report.missed, report.unknown, report.rate], [2,1,2,67]);
  assert.equal(report.priorities.find(p => p.code === "isolated").streak, 0);
});

test("match order determines trailing gains, repeated misses rank first", () => {
  const rows = [track(0, "no"), track(1, "no", "late"), track(2, "yes"),
    track(3, "no", "late"), track(4, "yes")].reverse();
  const {priorities} = summarizeProgress(games, rows, player);
  assert.equal(priorities[0].code, "late");
  assert.equal(priorities[0].missed, 2);
  assert.equal(priorities.find(p => p.code === "isolated").streak, 2);
});

const regroup = {domain: "teamwork", code: "isolated", title: "Regroup", action: "Ping", measure: "Together?"};
const timing = {...regroup, code: "late", title: "Synchronize", action: "Wait", measure: "Ready?"};
const now = new Date(2026, 11, 16, 12);
const attempt = (day, outcome, objective = regroup, hour = 9) => ({
  game: {played_at: new Date(2026, 11, day, hour).toISOString()}, objective, outcome
});

test("Monday starts a new plan with prior recurring setbacks but no carried scores", () => {
  const result = weeklyPlan([attempt(12, "Missed"), attempt(13, "Missed", regroup, 23)], timing, now);
  assert.equal(result.focus.code, regroup.code);
  assert.deepEqual([result.completed, result.missed, result.unknown, result.streak, result.stage], [0,0,0,0,"start"]);
  assert.equal(result.sessions.length, 3);
  assert.ok(result.sessions.every(s => typeof s === "string" && s.trim()));
});

test("weekly focus stays on the first attempt and unrelated goals do not break its streak", () => {
  const entries = [attempt(14, "Completed", regroup, 0), attempt(15, "Missed", timing)];
  const first = weeklyPlan(entries, timing, now);
  assert.equal(first.focus.code, regroup.code);
  assert.deepEqual([first.stage, first.completed, first.missed], ["repeat", 1, 0]);
  const result = weeklyPlan([...entries, attempt(16, "Completed")], timing, now);
  assert.deepEqual([result.streak, result.stage, result.next?.code], [2, "advance", timing.code]);
});

test("a missed or unresolved weekly attempt breaks progress", () => {
  const entries = [attempt(14, "Completed"), attempt(15, "Unknown")];
  const hold = weeklyPlan(entries, timing, now);
  assert.deepEqual([hold.stage, hold.streak, hold.unknown], ["hold", 0, 1]);
  const retry = weeklyPlan([...entries, attempt(16, "Missed")], timing, now);
  assert.deepEqual([retry.stage, retry.streak, retry.missed], ["retry", 0, 1]);
  assert.equal(retry.next, null);
});

test("an old clear streak and a future attempt do not count toward the current week", () => {
  const entries = [attempt(12, "Completed"), attempt(13, "Completed"),
    attempt(14, "Completed"), attempt(16, "Completed", regroup, 13)];
  const result = weeklyPlan(entries, regroup, now);
  assert.deepEqual([result.stage, result.streak, result.completed, result.next], ["repeat", 1, 1, null]);
});
