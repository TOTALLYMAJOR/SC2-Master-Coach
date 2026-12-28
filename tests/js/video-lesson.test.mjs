import test from "node:test";
import assert from "node:assert/strict";
import {lessonPlan, validClip, sampleAt, reading, clock} from "../../static/master-intel/lesson.js";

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
