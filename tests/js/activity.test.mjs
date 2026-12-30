import test from "node:test";
import assert from "node:assert/strict";
import { activityReader, bindActivity } from "../../static/master-intel/activity.js";

const plan = {digest:"a".repeat(64), pid:"2", rate:22.4, matchApm:89};
const trace = {player_id:"2", digest_sha256:plan.digest, loops_per_second:22.4,
  end_loop:1000, action_loops:[0, 13, 304, 305, 618, 640, 640, 641]};

test("seek forward or back, include this loop and exclude the left endpoint and the future", () => {
  const read = activityReader(plan, trace);
  assert.equal(read(335).apm, null);
  assert.equal(read(336).count, 3);
  assert.equal(read(640).count, 4);
  assert.equal(read(640).apm, 16);
  assert.equal(read(640).bars.at(-1), 3);
  assert.equal(read(641).count, 4);
  assert.equal(read(640).count, 4);
  assert.equal(read(1000).apm, 0);
  assert.equal(plan.matchApm, 89);
  for (const loop of [-1, 1001, 1.1, null]) assert.equal(read(loop), null);
});

test("every trailing one-second bin agrees with direct filtering at both rates", () => {
  for (const rate of [16, 22.4]) {
    const read = activityReader({...plan, rate}, {...trace, loops_per_second:rate});
    for (let at = 0; at <= 1000; at++) {
      const sample = read(at);
      const expected = trace.action_loops.filter(n => at - 15*rate < n && n <= at).length;
      assert.equal(sample.count, expected);
      assert.equal(sample.bars.length, 15);
      assert.equal(sample.bars.reduce((a,b) => a+b), expected);
      for (let i = 0; i < 15; i++) {
        const count = trace.action_loops.filter(n => (at-n)*5 >= i*(5*rate) && (at-n)*5 < (i+1)*(5*rate)).length;
        assert.equal(sample.bars[14-i], count);
      }
    }
  }
});

test("withhold the whole trace on stale identity, clock, corruption or no observations", () => {
  for (const change of [{player_id:"1"}, {digest_sha256:"c".repeat(64)}, {loops_per_second:16},
      {end_loop:640}, {end_loop:Infinity}, ...[[], [-1], [2,1], [null], [0.5], ["23"]].map(action_loops => ({action_loops}))]) {
    assert.equal(activityReader(plan, {...trace,...change}), null);
  }
  assert.equal(activityReader(plan, null), null);
});

test("the visible rate, text alternative and chart follow the cursor and clear after exit", () => {
  const nodes = {path:{setAttribute(key,value) { this[key]=value; }}, b:{}, small:{}};
  const node = {querySelector:key => nodes[key], setAttribute(key,value) { this[key]=value; }};
  const update = bindActivity(node, plan, trace);
  update(13);
  assert.equal(nodes.b.textContent, "2 actions");
  assert.match(node.title, /since the start/);
  update(640);
  assert.equal(nodes.b.textContent, "~16 APM");
  assert.match(node["aria-label"], /4 actions in the last 15 seconds/);
  assert.match(node.title, /SC2 calculates match APM separately/);
  assert.match(node.title, /skill/);
  assert.match(nodes.path.d, /^M/);
  update(1001);
  assert.equal(nodes.path.d, "");
  assert.equal(nodes.b.textContent, "Activity —");
  assert.match(node.title, /unavailable/);
});
