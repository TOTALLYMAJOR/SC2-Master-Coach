import test from "node:test";
import assert from "node:assert/strict";
import {matchHighlights, coachLesson, markerAt, fieldAdvice, dataTrack, sampleAt} from "../../static/master-intel/lesson.js";

const plan={focus:640,rate:16,series:[],samples:[],loops:[480,640,800],race:"Protoss"};
test("the data-only track covers long games without extending sparse or missing facts",()=>{
  const sample={second:100,workers:21};
  const record={...plan,rate:22.4,moment:{end_loop:909},samples:[sample]};
  const track=dataTrack(record,4163);
  assert.equal(track[0],0);
  assert.equal(track.at(-1),Math.ceil(22.4*4163));
  assert.equal(sampleAt(record.samples,1599),undefined);
  assert.equal(sampleAt(record.samples,1600),sample);
  assert.equal(sampleAt(record.samples,1900),undefined);
  assert.equal(dataTrack(record,999999),null);
  assert.equal(dataTrack({...record,samples:[]},60),null);
});
const sight={unit:"Probe",hidden:false,moving:true,x:.5,y:.4};
const seen={...sight,unit:"Zealot",x:.41};
const hidden={...sight,hidden:true};
const movie={loops:[640,900,1200,1800,1900,1910,2000,2100,2200],cues:{
  640:{...hidden,x:.5,y:.5}, 1200:{...hidden,y:.1}, 1800:hidden,
  1900:{...seen,moving:false}, 1910:{...seen,x:.94}, 2000:sight, 2100:seen, 2200:{...seen,moving:"yes"}
}};
test("full match picks actual off-opening frames with clear cues on the correct side",()=>{
  const found=matchHighlights(plan,movie);
  assert.deepEqual(found,{attention:1800,positioning:2100});
  for (const [lens,point] of Object.entries(found)) {
    const {steps}=coachLesson(plan,movie,lens,point);
    assert.equal(steps[0].loop,point);
    assert.equal(steps[1].loop,point);
    assert.equal(steps[0].observer,lens==="attention");
    assert.equal(steps[1].observer,!steps[0].observer);
    assert.match(steps[0].text,lens==="attention"? /Probe/ : /Zealot/);
    assert.ok(steps[2].loop<point);
    assert.equal(steps[2].observer,false);
  }
});
test("hidden observer evidence never supplies enemy information to player advice or marks",()=>{
  assert.equal(markerAt(movie,1800,false),null);
  assert.equal(markerAt(movie,1800,true).unit,"Probe");
  assert.deepEqual(fieldAdvice(plan,movie,1800),fieldAdvice(plan,null,1800));
  assert.match(fieldAdvice(plan,movie,2100).survive,/Block/);
  assert.equal(markerAt(movie,2101,true),null);
});
test("ignore off-frame, missing and malformed sightings and keep opening practice separate",()=>{
  assert.deepEqual(matchHighlights(plan,{loops:[1,3],cues:{1:{...sight,x:1.1},2:seen}}),{});
  assert.deepEqual(matchHighlights(plan,null),{});
  assert.deepEqual(matchHighlights(plan,{loops:[640],cues:{640:hidden}}),{attention:640});
  const economy={...plan,title:"Opening",action:"Check spending"};
  assert.deepEqual(coachLesson(economy,movie,"economy",1800),coachLesson(economy,movie,"economy"));
});
