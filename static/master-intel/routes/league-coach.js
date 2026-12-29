export const leagues = ["Bronze","Silver","Gold","Platinum","Diamond","Master","Grandmaster"];

export function coaching(c, league, race) {
  const rank = leagues.indexOf(league);
  const supply = ({Terran:"Supply Depot",Protoss:"Pylon",Zerg:"Overlord"})[race] || "supply provider";
  const pressure = c.cap && c.cap.limit > 0;
  const attrition = c.lost > 0 && c.lost > c.born;
  const saving = c.mine.minerals >= 300 && c.mine.food_used < c.mine.food_made;
  const focus = rank < 0 ? "Review" : leagues[rank];
  if (pressure && (rank <= 1 || !attrition)) {
    return {focus, moment:c.cap.start, title:"Make room for the next unit",
      action:rank === 0 ? "Check supply each time you train a worker. Start your next " + supply + " before you reach the cap."
        : "Before the next fight, check supply and queue a " + supply + " early enough to finish before the cap. Then check your worker queue.",
      target:"Next game, aim for no two consecutive capped samples in this window."};
  }
  if (attrition) {
    const options = [
      "You finished fewer army units than you lost. Check your queues, then rally reinforcements together before sending the next wave.",
      "Check the first loss. Could you have waited for reinforcements before committing?",
      "Compare your frontline with your allies at first contact. Identify a retreat route before the next engagement.",
      "Review the first trade against your reinforcement timing. Mark the last point where you could disengage.",
      "Review the first trade against the objective gained. Compare the cost of disengaging with the next reinforcement window."
    ];
    return {focus, moment:c.firstLoss, title:"Regroup before the next fight",
      action:options[Math.max(0,rank-2)],target:"Next game, regroup before feeding another wave into the same fight."};
  }
  return {focus, moment:null, title:saving ? "Check what the bank was for" : "Check your next production cycle",
    action:saving ? "You had minerals and supply room. Check for a planned expansion or upgrade before adding production."
      : "Check supply, available resources and your worker queue together before the next engagement.",
    target:rank >= 3 ? "Compare the next production cycle with your planned attack timing." : "Next game, check your queues whenever you return to base."};
}

// The local build contains aggregates only. No network or player identifiers.
export function comparison(report, analysis, player, c) {
  if (!report || !c || analysis?.source?.evidence_class !== "observed_replay" ||
      !/^[a-f0-9]{64}$/.test(report.digest) || report.digest !== analysis.source.digest_sha256 ||
      String(report.pid) !== String(player?.pid)) return null;
  return compatibleGroups(report,analysis,player,c);
}

// Use only a completed historical cohort for later games on the same patch.
// Matching by race and format does not establish the selected player's league.
export function historicalComparison(report, analysis, player, c) {
  const digest = analysis?.source?.digest_sha256;
  if (!report?.opening || report.digest === digest || !/^[a-f0-9]{64}$/.test(digest) ||
      !/^[a-f0-9]{64}$/.test(report.digest) || report.opening.digest !== report.digest ||
      report.source !== "SC2 Pulse / US 69 / random 3v3 / bracketed observations" ||
      !(Date.parse(analysis.replay?.date) >= Date.UTC(2026,11,17)) ||
      !analysis.players?.some(p => String(p.pid) === String(player?.pid) && p.race === "Terran") ||
      !c?.median || c.count !== 3) return null;
  return compatibleGroups(report,analysis,player,c);
}

// A later player can use a frozen, race-specific reference, never the source replay's notes.
export function raceReference(bundle,analysis,player,c) {
  if (!["Protoss","Zerg"].includes(player?.race) || !c?.median || c.count !== 3 ||
      !/^[a-f0-9]{64}$/.test(analysis.source?.digest_sha256) ||
      !analysis.players?.some(p => String(p.pid) === String(player.pid) && p.race === player.race) ||
      !Number.isFinite(analysis.replay.duration_seconds)) return null;
  const start = Date.parse(analysis.replay.date) - 1000*analysis.replay.duration_seconds;
  const candidates = bundle?.references?.[player.race];
  if (!Array.isArray(candidates)) return null;
  for (const ref of candidates) {
    if (ref?.race !== player.race || !(Date.parse(ref.cutoff) < start) ||
        ref.source !== "SC2 Pulse / US 69 / random 3v3 / bracketed observations") continue;
    const subjects = compatibleGroups(ref,analysis,player,c);
    if (subjects) return {report:ref,subjects};
  }
  return null;
}

function compatibleGroups(report, analysis, player, c) {
  if (!report || !c || analysis?.source?.evidence_class !== "observed_replay" ||
      player?.race !== (report.race || "Terran") ||
      analysis.replay?.category !== "Ladder" || analysis.replay.type !== "3v3" ||
      analysis.replay.release !== report.patch || !/^\d+(\.\d+){3}$/.test(report.patch) ||
      c.seconds !== 300 || c.mine.second !== 420 || report.minimum !== 10) return null;
  const columns = ["local","Gold","Platinum"].map(label => {
    const group = report.groups?.[label];
    if (!group || !Number.isSafeInteger(group.players) || group.players < 0 ||
        !Number.isSafeInteger(group.games) || group.games < 0) return null;
    const values = group.values;
    const ok = (label === "local" || Boolean(report.source)) && group.players >= report.minimum &&
      group.games > 0 && Array.isArray(values) && values.length === 4 &&
      values.every(n => Number.isFinite(n) && n >= 0);
    return {players:group.players, games:group.games, values:ok ? values : null};
  });
  return columns.every(Boolean) ? columns : null;
}

// Tracker samples use 16 loops/s. Faster replays play at 22.4 loops/s.
const fields = ["food_used", "workers", "mineral_rate", "minerals"];
const valid = n => Number.isFinite(n) && n >= 0;
function middle(rows, field) {
  const values = rows.map(row => row[field]).sort((a,b) => a-b);
  const i = Math.floor(values.length / 2);
  return (values[i] + values[values.length - 1 - i]) / 2;
}

function playerStats(byId, pid) {
  const record = byId?.[pid];
  if (pid == null || !Array.isArray(record?.stats) ||
      (record.pid != null && String(record.pid) !== String(pid))) return null;
  return record.stats;
}

// The scorecard and its fallback views must agree on whose evidence this is.
export function checkpointPlayer(analysis, pid) {
  if (!pid || analysis?.source?.evidence_class !== "observed_replay" ||
      !Array.isArray(analysis.players) || !playerStats(analysis.analysis_by_player, pid)) return null;
  const selected = analysis.players.filter(p => p?.pid != null && String(p.pid) === String(pid));
  return selected.length === 1 ? selected[0] : null;
}

export function checkpoint(analysis, pid, seconds = 300) {
  const me = checkpointPlayer(analysis, pid);
  if (!me || !Number.isInteger(me.team) || me.team < 1) return null;
  const {players, replay, analysis_by_player: byId} = analysis;
  const duration = replay?.duration_seconds;
  const tracker = replay?.tracker_duration_seconds;
  if (!valid(duration) || !valid(tracker) || !duration || !valid(seconds) || seconds > duration) return null;
  const speed = [1.4,1].find(rate => Math.abs(duration * rate - tracker) <= 2);
  if (!speed) return null;
  const end = Math.round(seconds * speed);
  const samples = player => {
    const ticks = new Map();
    for (const s of playerStats(byId, player.pid) || []) {
      if (!valid(s?.second) || s.second > end) continue;
      // Keep a gap at a conflicting tick, even when only one row has valid metrics.
      const usable = !ticks.has(s.second) && fields.every(k => valid(s[k])) &&
        valid(s.food_made) && s.food_made > 0;
      ticks.set(s.second, usable ? s : null);
    }
    return ticks;
  };
  const history = samples(me);
  const times = [...history.keys()].sort((a,b) => a-b);
  const mine = history.get(times.at(-1));
  if (!mine || end - mine.second > 10) return null;
  const opponents = players.filter(p => p && Number.isInteger(p.team) && p.team > 0 && p.team !== me.team);
  const count = players.length / 2;
  const aligned = opponents.map(p => samples(p).get(mine.second));
  const complete = count > 0 && opponents.length === count && replay.type === count + "v" + count &&
    players.filter(p => p?.team === me.team).length === count &&
    new Set(opponents.map(p => p.team)).size === 1 &&
    new Set(players.map(p => String(p.pid))).size === players.length && aligned.every(Boolean);
  const median = complete ? Object.fromEntries(fields.map(k => [k,middle(aligned,k)])) : null;

  // Only adjacent capped samples are evidence. Never infer continuous idle time.
  let run = null, cap = null;
  const time = t => Math.round(t / speed);
  const from = Math.max(0, mine.second - Math.round(120 * speed));
  for (const second of times) {
    const s = history.get(second);
    if (!s || s.second < from || s.food_used < s.food_made || s.food_made >= 200) {
      run = null;
      continue;
    }
    if (!run || s.second - run.last > 10) run = {first:s.second};
    run.last = s.second;
    if (run.last > run.first && (!cap || run.last - run.first > cap.span)) {
      cap = {start:time(run.first),end:time(run.last),span:run.last-run.first,limit:s.food_made};
    }
  }
  const events = byId[me.pid].combat_events;
  const army = Array.isArray(events) && events.length ? events.filter(e => e?.category === "army" &&
    String(e.owner_pid) === String(pid) && e.second > mine.second - Math.round(60 * speed) &&
    e.second <= mine.second) : null;
  const tally = kind => army?.filter(e => e.kind === kind).length ?? null;
  return {mine, median, cap, seconds:time(mine.second), born:tally("born"), lost:tally("died"),
    firstLoss:army?.find(e => e.kind === "died")?.second / speed, count};
}
// Read the same selected player's exact Faster tracker tick. Never carry forward an earlier sample.
export function timedComparison(bundle,analysis,player,minute) {
  const replay = analysis?.replay;
  if (![5,10,15].includes(minute) || analysis?.source?.evidence_class !== "observed_replay" ||
      !/^[a-f0-9]{64}$/.test(analysis.source.digest_sha256) ||
      !["Terran","Protoss","Zerg"].includes(player?.race) ||
      replay?.category !== "Ladder" || replay.type !== "3v3" || replay.release !== "5.0.17.98745" ||
      !Number.isFinite(replay.duration_seconds) || replay.duration_seconds < minute*60 ||
      !Array.isArray(analysis.players) || analysis.players.length!==6 ||
      !analysis.players.some(p=>String(p.pid)===String(player.pid) && p.race===player.race)) return null;
  const own = analysis.analysis_by_player?.[player.pid];
  const tick = minute*84;
  if (!Array.isArray(own?.stats) || (own.pid != null && String(own.pid)!==String(player.pid)) ||
      own.stats.filter(s=>s?.second===tick).length!==1) return null;
  const c = checkpoint(analysis,player.pid,minute*60);
  if (!c || c.mine.second!==tick || c.seconds!==minute*60) return null;
  const snapshots = bundle?.checkpoints?.[player.race];
  const start = Date.parse(replay.date) - replay.duration_seconds*1000;
  if (!Array.isArray(snapshots)) return null;
  const ref = snapshots.find(s=>s?.race===player.race && s.patch===replay.release &&
    s.minimum===10 && Date.parse(s.cutoff)<start && s.clocks?.[minute]);
  if (!ref) return null;
  const groups = ["Gold","Platinum"].map(name=>{
    const g=ref.clocks[minute][name];
    if (!g || !["build","patch"].includes(g.scope) ||
        ![g.players,g.games,g.exact].every(n=>Number.isSafeInteger(n) && n>=0) ||
        (g.scope==="build" && g.exact!==g.players)) return null;
    const ok=g.players>=10 && g.games>0 && Array.isArray(g.values) &&
      g.values.length===4 && g.values.every(valid);
    return {...g,name,values:ok ? g.values : null};
  });
  return groups.every(Boolean) ? {groups,mine:c.mine,ref} : null;
}
