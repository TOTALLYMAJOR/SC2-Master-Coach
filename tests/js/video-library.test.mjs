import test from "node:test";
import assert from "node:assert/strict";
import { libraryRows } from "../../static/master-intel/video-library.js";

const key="a".repeat(32), match_key="b".repeat(32);
const clip={case_id:"1",map:"First Map",matchup:"PvP",player_pid:"2",key,match_key,state:"saved"};
const match={...clip,case_id:"2",map:"Second Map",match_recorded:true};
const pending={...clip,case_id:"3",matchup:"PvZ",state:"missing"};
const older={case_id:"4",state:"legacy"};
const needPlayer={case_id:"5",map:"Choose",state:"choose"};
const games=[older,clip,needPlayer,pending,match];
const job={case_id:"3",player_pid:"2",phase:"paused",key,kind:"lesson"};
const ids=rows=>rows.map(r=>r.game.case_id);
test("saved matches and active requests lead a stable list without changing the source order",()=>{
  assert.deepEqual(ids(libraryRows(games,[job])),["3","2","1","4","5"]);
  assert.equal(games[0],older);
  assert.deepEqual(ids(libraryRows(games,[job],"saved")),["2","1"]);
  assert.deepEqual(ids(libraryRows(games,[job],"choose")),["5"]);
  assert.deepEqual(ids(libraryRows(games,[job],"legacy")),["4"]);
});
test("a missing lesson is eligible only outside its own active job",()=>{
  assert.deepEqual(libraryRows(games,[job],"missing"),[]);
  for (const update of [{phase:"failed"},{phase:"ready"},{player_pid:"1"},{case_id:"2"},{key:"changed"},{kind:"match",key:match_key}]) {
    assert.deepEqual(ids(libraryRows(games,[{...job,...update}],"missing")),["3"]);
  }
  assert.equal(libraryRows(games,[{...job,kind:"match",key:match_key}],"pending")[0].pending[0].kind,"match");
});
test("filter and search preserve player and match identity, never show stale errors",()=>{
  assert.deepEqual(ids(libraryRows(games,[],"all"," PvZ ")),["3"]);
  assert.deepEqual(ids(libraryRows(games,[],"saved","SECOND")),["2"]);
  assert.deepEqual(ids(libraryRows(games,[],"legacy","4")),["4"]);
  const failed={...job,phase:"failed",reason:"Check version"};
  assert.equal(libraryRows([pending],[failed])[0].failure,failed.reason);
  assert.equal(libraryRows([pending],[failed,job])[0].failure,"");
  assert.equal(libraryRows([pending],[{...failed,player_pid:"1"}])[0].failure,"");
});
