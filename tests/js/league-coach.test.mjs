import test from "node:test";
import assert from "node:assert/strict";
import { checkpoint } from "../../static/master-intel/routes/league-coach.js";

import { coaching, leagues } from "../../static/master-intel/routes/league-coach.js";
test("league changes advice only, unknown ranks remain generic", () => {
  const c = checkpoint(fixture(),2);
  c.lost = 8;
  const before = JSON.stringify(c);
  assert.match(coaching(c,"Silver","Terran").action,/Supply Depot/);
  assert.match(coaching(c,"Gold","Terran").action,/reinforcements/);
  assert.equal(coaching(c,"unknown","Terran").focus,"Review");
  assert.equal(new Set(leagues.map(l => coaching(c,l,"Terran").action)).size,7);
  assert.equal(JSON.stringify(c),before);
});

import { comparison } from "../../static/master-intel/routes/league-coach.js";
test("peer comparisons require matched replay, exact sample and qualified ranks", () => {
  const a = fixture(), me = {pid:2,race:"Terran"};
  a.source.digest_sha256 = "a".repeat(64);
  Object.assign(a.replay,{category:"Ladder",release:"5.0.17.98745"});
  const group = {players:11,games:8,values:[40,25,950,400]};
  const report = {digest:a.source.digest_sha256,pid:2,patch:a.replay.release,minimum:10,
    groups:{local:group,Gold:group,Platinum:{...group,players:9}}};
  const c = checkpoint(a,2);
  const run = () => comparison(report,a,me,c);
  assert.equal(run()[1].values,null);
  report.source = "test only";
  assert.deepEqual(run()[1].values,group.values);
  assert.equal(run()[2].values,null);
  assert.equal(comparison(report,a,{...me,pid:1},c),null);
  assert.equal(comparison(report,a,me,{...c,seconds:293}),null);
  report.patch = "5.0.16.1";
  assert.equal(run(),null);
});
function fixture() {
  const players = [1,2,3,4,5,6].map(pid => ({pid, team: pid <= 3 ? 1 : 2}));
  const analysis_by_player = {};
  for (const {pid} of players) {
    analysis_by_player[pid] = {stats:[280,290,300,410,420,430].map(second => ({
      second, food_used: second === 420 ? pid * 10 : 23, food_made: second <= 300 ? 23 : 70,
      minerals: 200, workers: 15, mineral_rate: 700
    }))};
  }
  analysis_by_player[2].combat_events = [
    {owner_pid:2, kind:"born", category:"army", second:390},
    {owner_pid:2, kind:"died", category:"army", second:410},
    {owner_pid:1, kind:"died", category:"army", second:400},
    {owner_pid:2, kind:"died", category:"army", second:421}
  ];
  return {players,analysis_by_player,source:{evidence_class:"observed_replay"},
    replay:{duration_seconds:600,tracker_duration_seconds:840,type:"3v3"}};
}

test("uses video time, excludes allies, counts only owned events through checkpoint", () => {
  const c = checkpoint(fixture(),"2",300);
  assert.equal(c.mine.food_used,20);
  assert.equal(c.median.food_used,50);
  assert.deepEqual([c.born,c.lost,c.cap.start,c.cap.end],[1,1,200,214]);
});
test("no inferred time, identity, missing enemy sample or synthetic claims", () => {
  const a = fixture();
  assert.equal(checkpoint(a,9,300),null);
  assert.equal(checkpoint(a,2,900),null);
  a.analysis_by_player[4].stats = [];
  assert.equal(checkpoint(a,2,300).median,null);
  delete a.replay.tracker_duration_seconds;
  assert.equal(checkpoint(a,2,300),null);
  const demo = fixture();
  demo.source.evidence_class = "synthetic";
  assert.equal(checkpoint(demo,2,300),null);
});

test("checkpoint rejects conflicting player identity and ambiguous roster slots", () => {
  const a = fixture();
  a.analysis_by_player[2].pid = 4;
  assert.equal(checkpoint(a,2), null);
  a.analysis_by_player[2].pid = "2";
  assert.equal(checkpoint(a,2).mine.food_used, 20);
  a.players[0].pid = "2";
  assert.equal(checkpoint(a,2), null);
  assert.equal(openingModel(a,a.players[1],null,null), null);
});

test("checkpoint never picks a winner between duplicate personal samples", () => {
  const a = fixture();
  const stats = a.analysis_by_player[2].stats;
  const tick = stats.find(s => s.second === 420);
  stats.push({...tick, food_used:99});
  assert.equal(checkpoint(a,2), null);
  stats.reverse();
  assert.equal(checkpoint(a,2), null);
  stats[0].workers = null;
  assert.equal(checkpoint(a,2), null);
});

test("checkpoint keeps personal evidence when an opponent is ambiguous", () => {
  const a = fixture();
  const enemy = a.analysis_by_player[4];
  const clean = checkpoint(a,2);
  enemy.pid = 5;
  assert.deepEqual(checkpoint(a,2), {...clean, median:null});
  enemy.pid = "4";
  const tick = enemy.stats.find(s => s.second === 420);
  enemy.stats.push({...tick, food_used:99});
  assert.deepEqual(checkpoint(a,2), {...clean, median:null});
  enemy.stats.at(-1).second = 430;
  assert.deepEqual(checkpoint(a,2), clean);
});

test("checkpoint breaks a cap run at a disputed tick without losing a later valid score", () => {
  const a = fixture();
  const stats = a.analysis_by_player[2].stats;
  const clean = checkpoint(a,2);
  assert.ok(clean.cap);
  stats.push({...stats[1], food_made:50});
  stats.reverse();
  assert.deepEqual(checkpoint(a,2), {...clean, cap:null});
});

import { alignedOpening } from "../../static/master-intel/routes/opening.js";

test("opening requires aligned samples, identity and verified endpoints", () => {
  const rows = Array.from({length:43}, (_,i) => [i*160 || 1, 20, 18, 700]);
  const stats = rows.map(([,food_used,workers,mineral_rate],i) =>
    ({second:i*10, food_used, workers, mineral_rate}));
  const meta = {source:"test", digest:"a".repeat(64), pid:2};
  const report = {...meta, opening:{...meta, You:rows, Gold:rows, Platinum:rows}};
  const subjects = [null,{values:[20,18,700]},{values:[20,18,700]}];
  const read = () => alignedOpening(report, subjects, stats);
  assert.equal(read().length,3);
  report.pid = 1;
  assert.equal(read(), null);
  report.pid = 2;
  stats[15].second++;
  assert.equal(read(), null);
  stats[15].second--;
  subjects[1].values[2]++;
  assert.equal(read(), null);
  subjects[1].values[2]--;
  report.opening.Platinum = rows.slice(1);
  assert.equal(read(), null);
});

import { openingModel, openingNote } from "../../static/master-intel/routes/opening.js";
import { historicalComparison } from "../../static/master-intel/routes/league-coach.js";

test("automatic opening isolates players and supplies short-game coaching without peer data", () => {
  const me = {pid:6,race:"Protoss",team:1};
  const stats = [0,10,20].map(second => ({second,food_used:15,food_made:15,workers:12,minerals:90,mineral_rate:500}));
  const analysis = {players:[me,{pid:1,team:2}],source:{evidence_class:"observed_replay"},
    replay:{type:"1v1",duration_seconds:20,tracker_duration_seconds:20},
    analysis_by_player:{6:{pid:6,stats,combat_events:[{owner_pid:1,kind:"died",category:"worker",second:10}]},1:{stats}}};
  const get = () => openingModel(analysis,me,null,null);
  assert.deepEqual(get().names,["You","Enemy median"]);
  assert.equal(get().tips.length,1);
  assert.match(get().tips[0][1],/Pylon/);
  stats[2].minerals = 850;
  stats[2].food_made = 23;
  assert.match(get().tips.at(-1)[1],/850 minerals banked with 8 supply free/);
  analysis.analysis_by_player[1].stats = stats.slice(1);
  assert.deepEqual(get().names,["You"]);
  analysis.analysis_by_player[6].pid = 1;
  assert.equal(get(),null);
  analysis.analysis_by_player[6].pid = 6;
  analysis.source.evidence_class = "synthetic";
  assert.equal(get(),null);
});

test("only visible, in-window clip cues and supported routes can be annotated", () => {
  const p = {x:0.2,y:0.4,hidden:true};
  const clip = {loops:[160],loops_per_second:16,cues:{160:p}};
  assert.equal(openingNote(clip,20),null);
  p.hidden = false;
  assert.equal(openingNote(clip,9),null);
  assert.equal(openingNote(clip,20).loop,160);
  clip.warnings = [{loop:160,loss_loop:180,frames:{160:p},action:"Retreat",
    response:{escape:{points:[[0,0],[1,1]],fits:true,exposed:false}}}];
  assert.match(openingNote(clip,20).arrow,/640 360/);
  clip.warnings[0].response.escape.exposed = true;
  assert.equal(openingNote(clip,20).arrow,"");
});

test("fixed historical cohort excludes earlier games, other patches, races and the original game", () => {
  const player = {pid:6,race:"Terran"};
  const group = {players:10,games:10,values:[43,29,1100,300]};
  const digest = "a".repeat(64);
  const report = {digest,opening:{digest},source:"SC2 Pulse / US 69 / random 3v3 / bracketed observations",
    groups:{Gold:group,Platinum:group,local:group},minimum:10,patch:"5.0.17.98745"};
  const a = {players:[player],source:{digest_sha256:"b".repeat(64),evidence_class:"observed_replay"},
    replay:{type:"3v3",category:"Ladder",release:report.patch,date:"2026-12-26 12:00:00+00:00"}};
  const get = () => historicalComparison(report,a,player,{count:3,median:{},seconds:300,mine:{second:420}});
  assert.equal(get()[1].values[0],43);
  a.replay.date = "2026-12-15";
  assert.equal(get(),null);
  a.replay.date = "2026-12-20";
  player.race = "Zerg";
  assert.equal(get(),null);
  player.race = "Terran";
  a.replay.release = "5.1.1.1";
  assert.equal(get(),null);
  a.replay.release = report.patch;
  a.source.digest_sha256 = digest;
  assert.equal(get(),null);
});

import { laterWindows } from "../../static/master-intel/routes/opening.js";
import { raceReference } from "../../static/master-intel/routes/league-coach.js";

test("race-specific references are historical and enforce each league's minimum", () => {
  const player={pid:6,race:"Protoss"};
  const a={source:{digest_sha256:"b".repeat(64),evidence_class:"observed_replay"},players:[player],
    replay:{date:"2026-12-25T02:00:00Z",duration_seconds:900,type:"3v3",category:"Ladder",release:"5.0.17.98745"}};
  const group={games:10,players:12,values:[45,30,1075,280]};
  const ref={race:"Protoss",cutoff:"2026-12-25T00:00:00Z",source:"SC2 Pulse / US 69 / random 3v3 / bracketed observations",
    minimum:10,patch:a.replay.release,groups:{local:group,Gold:group,Platinum:{...group,players:9}}};
  const get=()=>raceReference({references:{Protoss:[ref],Zerg:[ref]}},a,player,{count:3,median:{},mine:{second:420},seconds:300});
  assert.equal(get().subjects[1].values[0],45);
  assert.equal(get().subjects[2].values,null);
  player.race="Zerg";
  assert.equal(get(),null);
  player.race="Protoss";
  ref.cutoff="2026-12-25T01:55:00Z";
  assert.equal(get(),null);
});

test("later reviews split once at 5 and 12 minutes, ignore other players and reject invalid clocks", () => {
  const player={pid:6,race:"Protoss"};
  const stats=[420,430,440,1000,1008,1010,1020,1100].map(second => ({
    second,food_used:80,food_made:240,workers:40,mineral_rate:900,minerals:second}));
  const combat_events=[420,425,432,1008,1012,1014].map(second => ({kind:"died",category:"worker",owner_pid:second===1014?1:6,second}));
  const a={source:{evidence_class:"observed_replay"},replay:{duration_seconds:800,tracker_duration_seconds:1120},
    analysis_by_player:{6:{pid:6,stats,combat_events}}};
  const [mid,late]=laterWindows(a,player,22.4);
  assert.equal(mid.times.length,4);
  assert.equal(late.times.length,3);
  assert.match(mid.tips[0][1],/2 workers/);
  assert.match(late.tips[0][1],/120 supply free/);
  a.replay.tracker_duration_seconds=1121;
  stats.push({...stats.at(-1),second:1121});
  const final = laterWindows(a,player,22.4)[1];
  assert.equal(final.times.length,4);
  assert.equal(final.times.at(-1),800);
  assert.equal(laterWindows(a,player,16).length,0);
  a.analysis_by_player[6].pid=3;
  assert.equal(laterWindows(a,player,22.4).length,0);
});

import { timedComparison } from "../../static/master-intel/routes/league-coach.js";

test("clock medians reject stale samples, mismatched race, later evidence and sparse groups", () => {
  const me={pid:6,race:"Protoss",team:1};
  const stat={second:840,food_used:101,workers:54,food_made:149,minerals:2830,mineral_rate:1539};
  const a={source:{evidence_class:"observed_replay",digest_sha256:"e".repeat(64)},
    replay:{duration_seconds:1068,tracker_duration_seconds:1495,date:"2026-12-26T17:02:39Z",category:"Ladder",type:"3v3",release:"5.0.17.98745"},
    players:[me,...[1,2,3,4,5].map(pid=>({pid,team:pid<4?2:1}))],analysis_by_player:{6:{pid:6,stats:[stat]}}};
  const group={scope:"build",games:9,players:10,exact:10,values:[91,41,1200,580]};
  const ref={patch:a.replay.release,race:me.race,minimum:10,cutoff:"2026-12-26T16:44:00Z",
    clocks:{10:{Gold:group,Platinum:{...group,exact:9,players:9}}}};
  const read=()=>timedComparison({checkpoints:{Protoss:[ref]}},a,me,10);
  assert.equal(read().mine.workers,54);
  assert.equal(read().groups[1].values,null);
  stat.second=839;
  assert.equal(read(),null);
  stat.second=840;
  ref.race="Zerg";
  assert.equal(read(),null);
  ref.race="Protoss";
  ref.cutoff="2026-12-26T16:55:00Z";
  assert.equal(read(),null);
});
