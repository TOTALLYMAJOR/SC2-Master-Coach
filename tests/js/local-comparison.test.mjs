import test from "node:test";
import assert from "node:assert/strict";
import { compareLocalReplays } from "../../static/master-intel/routes/local-comparison.js";
import { render } from "../../static/master-intel/routes/compare.js";

// Constructed case responses exercise the parser contract. They contain no real player evidence.
function fixture(id, { map = "Practice LE", patch = "5.0.17.98745", team = false,
  swap = false, race = "Terran", opponent = "Protoss", stats = {} } = {}) {
  const digest_sha256 = id.repeat(64);
  const case_id = digest_sha256.slice(0,16);
  const pid = swap ? (team ? 4 : 2) : 1;
  const type = team ? "3v3" : "1v1";
  const side = team ? [race,"Protoss","Zerg"] : [race];
  const enemy = team ? [opponent,"Zerg","Zerg"] : [opponent];
  const races = swap ? [...enemy,...side] : [...side,...enemy];
  const players = races.map((race,i) => ({
    pid:i+1, name:"Fixture " + id + (i+1), race, team:i < side.length ? 1 : 2,
  }));
  const matchup = team
    ? "3v3 · " + [1,2].map(n => players.filter(p => p.team === n).map(p => p.race[0]).join("")).join(" vs ")
    : race[0] + "v" + opponent[0];
  const sample = {second:300,workers:22,food_used:40.1,food_made:47,minerals:310,gas:0,...stats};
  const source = {parser:"sc2reader",digest_sha256};
  const envelope = {
    schema_version:"1.0",source,player:{pid,race,matchup},
    compatibility_fingerprint:{
      status:"complete",evidence_class:"observed_replay_with_derived_duration_bucket",
      race,matchup,map,patch,game_mode:type,
    },
    resource_samples:[{...sample,evidence_class:"observed_replay"}],
  };
  const record = {pid,matchup,stats:[sample],hard_data:{
    evidence_boundary:{facts:"observed_replay"},fact_envelope:envelope,
  }};
  return {
    ok:true,selection_authority:"player_report",selected_player_pid:String(pid),
    manifest:{case_id,digest_sha256,metadata_revision:id.repeat(32),players,map,patch},
    analysis:{players,case:{id:case_id},replay:{type,map,release:patch},
      source:{...source,evidence_class:"observed_replay"},analysis_by_player:{[pid]:record}},
  };
}

test("compares exact tracker samples for two explicitly identified players without changing ownership", () => {
  const mine = fixture("a");
  const ref = fixture("b",{swap:true,stats:{workers:19,food_used:40.3,minerals:0,gas:120}});
  ref.selected_player_pid = null;
  ref.selection_authority = "withheld";
  const before = JSON.stringify([mine,ref]);
  const result = compareLocalReplays(mine,ref,"2");
  assert.equal(result.status,"calculated");
  assert.equal(result.second,300);
  assert.equal(result.reference.name,"Fixture b2");
  assert.equal(result.reference.caseId,ref.manifest.case_id);
  assert.deepEqual(result.rows.map(r => r.delta),[3,-0.2,0,310,-120]);
  assert.equal(JSON.stringify([mine,ref]),before);
  assert.equal(compareLocalReplays(mine,ref,"1").status,"withheld");
});

test("aligns selected sides in 3v3 and rejects mismatched fingerprints across games", () => {
  const mine = fixture("a",{team:true});
  const ref = fixture("b",{team:true,swap:true});
  assert.equal(compareLocalReplays(mine,ref,"4").status,"calculated");
  for (const options of [{map:"Other LE"},{patch:"5.0.17.12345"},{race:"Zerg"},
    {opponent:"Terran"},{team:false},{map:"Unknown"},{patch:"Unknown"}]) {
    const result = compareLocalReplays(mine,fixture("b",{team:true,...options}),"1");
    assert.equal(result.status,"withheld",JSON.stringify(options));
    assert.equal(result.rows,undefined);
  }
});

test("requires distinct cases and a current saved player report only for the target", () => {
  assert.match(compareLocalReplays(fixture("a"),fixture("a"),"1").reason,/different replays/);
  for (const override of [{selection_authority:"inferred"},{selected_player_pid:null},
    {selection_recovery_required:true},{selected_player_pid:"9"}]) {
    assert.equal(compareLocalReplays({...fixture("a"),...override},fixture("b"),"1").status,"withheld");
  }
});

test("rejects demos, drifted identities, missing or disputed samples and unsupported rosters on either side", () => {
  for (const mutate of [
    d => d.analysis.source.evidence_class = "synthetic_demo",
    d => d.analysis.source.parser = "demo",
    d => d.analysis.source.digest_sha256 = "c".repeat(64),
    d => d.manifest.case_id = "c".repeat(16),
    d => d.analysis.case.id = "c".repeat(16),
    d => d.analysis.players[1].pid = 1,
    d => d.analysis.players[1].team = 1,
    d => d.analysis.players[0].name = "Player 1",
    d => d.analysis.replay.type = "2v2",
    (d,r) => r.pid = 2,
    (d,r) => r.stats.push({...r.stats[0]}),
    (d,r) => r.stats[0].second = 299,
    (d,r,e) => e.player.pid = 2,
    (d,r,e) => e.source.digest_sha256 = "c".repeat(64),
    (d,r,e) => e.compatibility_fingerprint.status = "incomplete",
    (d,r,e) => e.compatibility_fingerprint.matchup = "PvT",
    (d,r,e) => e.compatibility_fingerprint.map = "Other LE",
    (d,r,e) => e.resource_samples.push({...e.resource_samples[0]}),
    (d,r,e) => e.resource_samples[0].second = 301,
    (d,r,e) => e.resource_samples[0].evidence_class = "synthetic",
  ]) {
    const bad = fixture("b");
    const record = bad.analysis.analysis_by_player[1];
    mutate(bad,record,record.hard_data.fact_envelope);
    for (const pair of [[fixture("a"),bad],[bad,fixture("a")]]) {
      assert.equal(compareLocalReplays(...pair,"1").status,"withheld",String(mutate));
    }
  }
});

test("an invalid or contradictory field withholds only its difference, never replacing it with zero", () => {
  const ref = fixture("b",{stats:{workers:null,food_used:NaN,food_made:"16",minerals:-1,gas:0}});
  const run = () => compareLocalReplays(fixture("a"),ref,"1");
  assert.deepEqual(run().rows.map(r => r.delta),[null,null,null,null,0]);
  ref.analysis.analysis_by_player[1].stats[0].gas = 120;
  assert.equal(run().status,"withheld");
});

// Exercise route callbacks in Node without a live profile, network or browser.
async function controls(players = []) {
  const mine = fixture("a"), ref = fixture("b");
  ref.analysis.players[0].name = "<img src=x>";
  const recent = [mine,ref].map(d => ({
    ...d.manifest,integrity_status:"verified_local",source_evidence_class:"observed_replay",
  }));
  const elements = {};
  const root = {querySelector(selector) {
    return elements[selector.slice(1)] ??= {
      value:"",addEventListener(name,handler) {this[name] = handler;},
      set innerHTML(html) {this.html = html; this.value = html.match(/<option value="([^"]*)"/)?.[1] || "";},
      set textContent(text) {this.html = text;},
    };
  }};
  root.querySelector("#compareReplay").value = mine.manifest.case_id;
  root.querySelector("#comparePlayer").value = players[0]?.player_id || "";
  const app = {
    state:{players,recent,routeToken:1,loads:{recent:{hasValue:true},players:{hasValue:true}}},
    safe:x => String(x).replaceAll("<","&lt;").replaceAll(">","&gt;"),
    routePath:(name,id) => "#/" + name + "/" + id,resourceIssueMarkup:() => "",
    refreshSummary:async () => {},wireResourceRetry() {},resourceStale:() => false,
    api:{caseDetail:async id => id === mine.manifest.case_id ? mine : ref},
  };
  await render({root,route:{query:new URLSearchParams()},app});
  elements.referencePlayer.value = "1";
  elements.referencePlayer.change();
  return {elements,app,ref};
}

test("Compare works without a pack, escapes source names and discards late or stale records", async () => {
  const {elements:e,app,ref} = await controls();
  assert.equal(e.runComparison.disabled,true);
  await e.compareLocal.click();
  assert.match(e.localResult.html,/5:00 on the tracker clock/);
  assert.match(e.localResult.html,/&lt;img/);
  assert.doesNotMatch(e.localResult.html,/<img/);
  assert.match(e.localResult.html,/bbbbbbbbbbbbbbbb/);
  const pending = e.compareLocal.click();
  e.referencePlayer.value = "";
  e.referencePlayer.change();
  await pending;
  assert.doesNotMatch(e.localResult.html,/<table/);
  assert.equal(e.compareLocal.disabled,true);
  e.referencePlayer.value = "1";
  e.referencePlayer.change();
  ref.manifest.metadata_revision = "changed";
  await e.compareLocal.click();
  assert.match(e.localResult.html,/replay changed/);
  app.api.caseDetail = async () => {throw new Error("Case integrity check failed");};
  await e.compareLocal.click();
  assert.match(e.localResult.html,/integrity check failed/);
  assert.equal(e.compareLocal.disabled,false);
});

test("demo and publisher-declared pack matches never produce replay deltas", async () => {
  const pack = {player_id:"pack",display_name:"Example",identity_label:"Publisher-declared",
    race:"Terran",patch_coverage:["5.0.17.98745"],coverage:{matchups:["TvP"]}};
  const {elements:e} = await controls([pack]);
  await e.runComparison.click();
  assert.match(e.comparisonResult.html,/Basic context match/);
  assert.match(e.comparisonResult.html,/calculated comparison is still withheld/);
  assert.doesNotMatch(e.comparisonResult.html,/<table/);
  pack.pack_synthetic = true;
  await e.runComparison.click();
  assert.match(e.comparisonResult.html,/Demo records/);
});
