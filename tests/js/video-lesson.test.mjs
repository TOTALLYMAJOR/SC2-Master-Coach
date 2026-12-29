import test from "node:test";
import assert from "node:assert/strict";
import {lessonPlan, validClip, sampleAt, reading, clock, coachLesson, frameCue, markerAt} from "../../static/master-intel/lesson.js";

function input() {
  const digest_sha256 = "a".repeat(64);
  const source = {digest_sha256, evidence_class:"observed_replay"};
  const fact_envelope = {player:{pid:2}, source:{digest_sha256}, resource_samples:[
    {second:30, food_used:14, food_made:15, evidence_class:"observed_replay"},
    {second:35, food_used:4, evidence_class:"synthetic"},
    {second:40, food_used:15, food_made:15, evidence_class:"observed_replay"}
  ]};
  return {
    selectedPid:"2",caseId:"a".repeat(16),manifest:{case_id:"a".repeat(16),digest_sha256},
    analysis:{source, players:[{pid:2}], analysis_by_player:{2:{hard_data:{fact_envelope}}}},
    learning:{selected_player_pid:"2",lesson_moment:{label:"Supply block",key:"c".repeat(32),
      start_loop:416,event_start_loop:640,end_loop:909,loops_per_second:22.4}}
  };
}

test("survival and main suggestions only use current player vision and recent supply", async () => {
  const {fieldAdvice,lessonReminder} = await import("../../static/master-intel/lesson.js");
  const plan = {...lessonPlan(input()),race:"Protoss",provider:"Pylon",supported:true,code:"SUPPLY_BLOCK_EXPOSURE",
    focus:640,rate:22.4,samples:[{second:40,food_used:15,food_made:15,minerals:50}]};
  const enemy = {unit:"Oracle",moving:true,x:0.5,y:0.2,hidden:true};
  const clip = {cues:{640:enemy}};
  assert.deepEqual(fieldAdvice(plan,clip,640),fieldAdvice(plan,null,640));
  assert.match(fieldAdvice(plan,clip,640).build,/Save 100 minerals for a Pylon/);
  assert.doesNotMatch(fieldAdvice(plan,clip,639).build,/Pylon/);
  assert.doesNotMatch(fieldAdvice(plan,clip,900).build,/Pylon/);
  enemy.hidden = false;
  assert.match(fieldAdvice(plan,clip,640).survive,/anti-air/);
  assert.equal(lessonReminder(plan).second,28.5);
  assert.equal(lessonReminder({...plan,supported:false}),null);
});

test("full playback rejects a foreign selection, missing samples and a shortened end", async () => {
  const {validMatch} = await import("../../static/master-intel/lesson.js");
  const c = input();
  c.analysis.replay = {duration_seconds:60};
  const key = "e".repeat(32);
  c.learning.full_match = {duration_seconds:60,loops_per_second:22.4,fps:8,key};
  const plan = lessonPlan(c);
  const loops = Array.from({length:479},(_,i) => 6 + Math.round(i*2.8));
  const video = {loops,width:1280,height:360,player_id:2,actual_game_render:true,
    fps:8,loops_per_second:22.4,end_trimmed:false,game_duration_loops:loops.at(-1),
    first_camera_loop:5,head_trim_loops:6,base_url:"/api/intel/cases/"+c.caseId+"/matches/"+key+"/frames/"};
  assert.ok(validMatch(plan,video));
  for (const bad of [{player_id:1},{loops:loops.slice(0,-1)},{end_trimmed:true},
    {base_url:"/bad/"},{loops:[loops[0],loops.at(-1)]},{fps:4}]) {
    assert.equal(validMatch(plan,{...video,...bad}),false);
  }
});

test("player and source must match the persisted replay", () => {
  for (const mutate of [
    c => c.manifest.case_id = "another",
    c => c.analysis.source.evidence_class = "synthetic",
    c => c.analysis.analysis_by_player[2].hard_data.fact_envelope.player.pid = 1,
    c => c.analysis.analysis_by_player[2].hard_data.fact_envelope.source.digest_sha256 = "b".repeat(64),
    c => c.learning.selected_player_pid = "1",
    c => c.learning.lesson_moment.key = "../old-case"
  ]) {
    const c = input();
    mutate(c);
    assert.equal(lessonPlan(c),null);
  }
});

test("only this case's paired frames at this time are playable", () => {
  const plan = lessonPlan(input());
  const clip = {fps:8,width:1280,height:360,actual_game_render:true,player_id:2,
    loops_per_second:22.4,loops:plan.loops,base_url:"/api/cases/"+plan.caseId+"/frames/clip-"+plan.moment.key+"/"};
  assert.ok(validClip(plan,clip));
  for (const bad of [{player_id:1},{observer_only:true},{actual_game_render:false},{fps:1},
    {loops:[416,500]},{loops:[430,430,909]},{loops:[400,780]},{base_url:"/api/cases/other/frames/"}])
    assert.ok(!validClip(plan,{...clip,...bad}));
});

test("scrubbing never shows a future sample or labels missing values as zero", () => {
  const plan = lessonPlan(input());
  assert.equal(clock(640,22.4),"0:28.5");
  assert.equal(reading(sampleAt(plan.series,639))[0],"14 / 15");
  assert.deepEqual(reading(sampleAt(plan.series,640)),["15 / 15","—","—"]);
  assert.equal(sampleAt(plan.series,881),undefined);
});

test("match APM belongs to the selected PID, including zero, never an inferred frame rate", () => {
  const c = input();
  c.analysis.match_apm_by_pid = {1:99,2:89};
  assert.equal(lessonPlan(c).matchApm,89);
  c.analysis.match_apm_by_pid[2] = 0;
  assert.equal(lessonPlan(c).matchApm,0);
  for (const bad of [undefined,"89",null,Infinity,-1]) {
    c.analysis.match_apm_by_pid[2] = bad;
    assert.equal(lessonPlan(c).matchApm,null);
  }
});

test("an observer cue belongs to its frame and never marks hidden units on the player's screen", () => {
  const cue = {unit:"CommandCenterFlying",hidden:true,moving:true,x:0.3,y:0.6};
  const clip = {loops:[416,640,700,909],cues:{640:{...cue,unit:"SCV",hidden:false},700:cue}};
  assert.equal(markerAt(clip,700,false),null);
  assert.equal(markerAt(clip,700,true).unit,"Command Center in flight");
  assert.equal(markerAt(clip,640,false).unit,"SCV");
  assert.equal(markerAt(clip,701,true),null);
  const lesson = coachLesson(lessonPlan(input()),clip,"attention");
  assert.deepEqual(lesson.steps.map(s => [s.loop,s.observer]),[[640,false],[700,true],[416,false]]);
  for (const bad of [{x:NaN},{y:1.2},{hidden:1},{moving:null},{unit:"<div>"}]) {
    assert.equal(frameCue({cues:{700:{...cue,...bad}}},700),null);
  }
});

test("lenses distinguish measured supply from a suggestion and still work without footage", () => {
  const c = input();
  c.learning.one_priority_correction = {code:"SUPPLY_BLOCK_EXPOSURE",status:"provisional",
    evidence_anchor:{status:"calculated",start_second:40}};
  c.analysis.analysis_by_player[2].hard_data.fact_envelope.player.race = "Protoss";
  const plan = lessonPlan(c);
  const lesson = coachLesson(plan,null,"economy");
  assert.match(lesson.steps[0].text,/14\/15.*0:21.4.*15\/15.*0:28.5/);
  assert.match(lesson.steps[2].text,/Pylon/);
  for (const lens of ["attention","positioning"]) {
    assert.match(coachLesson(plan,null,lens).steps[0].text,/timeline/);
    const row = coachLesson(plan,{loops:plan.loops,cues:{}},lens);
    assert.match(row.steps[0].text,/same camera/);
    assert.doesNotMatch(row.steps[0].text,/enemy/);
  }
});
