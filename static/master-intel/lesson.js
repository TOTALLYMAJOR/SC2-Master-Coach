// Video and report times share simulation loops. Tracker seconds always span 16 loops.
const finite = Number.isFinite;
export function lessonPlan({caseId, manifest, analysis, selectedPid, learning}) {
  const pid = String(selectedPid);
  const digest = analysis.source?.digest_sha256;
  const facts = analysis.analysis_by_player?.[pid]?.hard_data?.fact_envelope;
  if (!/^[0-9a-f]{64}$/.test(digest) || analysis.source.evidence_class !== "observed_replay"
      || manifest.case_id !== caseId || manifest.digest_sha256 !== digest
      || !analysis.players?.some(p => String(p.pid) === pid)
      || String(learning?.selected_player_pid ?? pid) !== pid
      || String(facts?.player?.pid) !== pid || facts.source?.digest_sha256 !== digest) return null;
  const samples = (facts.resource_samples || []).filter(row => row.evidence_class === "observed_replay"
    && Number.isInteger(row.second) && row.second >= 0).sort((a,b) => a.second-b.second);
  const moment = learning?.lesson_moment;
  if (!moment || !/^[a-f0-9]{32}$/.test(moment.key)
      || ![16,22.4].includes(moment.loops_per_second)
      || ![moment.start_loop,moment.event_start_loop,moment.end_loop].every(Number.isInteger)
      || moment.start_loop < 0 || moment.event_start_loop < moment.start_loop
      || moment.event_start_loop > moment.end_loop || moment.end_loop <= moment.start_loop
      || moment.end_loop - moment.start_loop > 24 * moment.loops_per_second) return null;
  const {start_loop: start, end_loop: end, event_start_loop: focus, loops_per_second: rate} = moment;
  const loops = [start];
  while (loops.at(-1) < end) loops.push(Math.min(end, start + Math.round(loops.length * rate / 8)));
  const series = samples.filter(row => row.second * 16 <= end && row.second * 16 >= start - 16 * 15);
  const correction = learning.one_priority_correction;
  const supported = moment.label !== "Opening review" && correction?.status === "provisional"
    && correction.evidence_anchor?.status === "calculated" && correction.evidence_anchor.start_second * 16 === focus;
  const provider = {Protoss:"Pylon", Terran:"Supply Depot", Zerg:"Overlord"}[facts.player.race];
  const cue = supported && {
    SUPPLY_BLOCK_EXPOSURE: [provider ? "Start your next " + provider + " earlier" : "Make room for the next unit",
      "Watch when your supply fills up. Start adding capacity before the next production cycle."],
    WORKER_CONTINUITY_STALL: ["Check your worker count",
      "Look for a lost worker or a planned pause before changing your production."],
    MINERAL_FLOAT_EXPOSURE: ["Plan your next mineral spend",
      "Check what you were saving for before adding another production cycle."],
    PRODUCTION_IDLE_EXPOSURE: ["Check the next production cycle",
      "Look for an open queue and check whether you had the resources to use it."],
  }[correction.code];
  const apm = analysis.match_apm_by_pid?.[pid];
  const player = analysis.players.find(p => String(p.pid) === pid);
  const other = analysis.players.find(p => String(p.pid) !== pid);
  const race = p => ({Protoss:"P", Terran:"T", Zerg:"Z"})[p?.race];
  const matchup = analysis.players.length === 2 && race(player) && race(other)
    ? race(player) + "v" + race(other) : analysis.replay?.type;
  const full = learning.full_match;
  const match = full && /^[a-f0-9]{32}$/.test(full.key) && full.fps === 8 &&
    full.loops_per_second === rate && Number.isInteger(full.duration_seconds) &&
    full.duration_seconds === analysis.replay?.duration_seconds &&
    full.duration_seconds > 0 && full.duration_seconds <= 3600 ? full : null;
  return {caseId, pid, digest, moment, rate, focus, loops, series, samples, supported, match,
    race: facts.player.race,
    provider, matchup, code: supported ? correction.code : null,
    matchApm: finite(apm) && apm >= 0 ? apm : null,
    title: cue ? cue[0] : "Review your opening",
    action: cue ? cue[1] : "Watch your resources and choose one timing to review.",
    map: analysis.replay?.map || manifest.map || "Replay"};
}

export function validClip(plan, clip) {
  const {caseId,pid,moment,rate,focus} = plan;
  const loops = clip?.loops;
  return clip?.actual_game_render === true && !clip.observer_only && String(clip.player_id) === pid
    && clip.fps === 8 && clip.loops_per_second === rate && clip.width === 1280 && clip.height === 360
    && clip.base_url === "/api/cases/" + caseId + "/frames/clip-" + moment.key + "/"
    && Array.isArray(loops) && loops.length >= 2 && loops.length <= 200
    && loops[0] <= focus && loops.at(-1) >= focus
    && loops.every((n,i) => Number.isInteger(n) && n >= moment.start_loop && n <= moment.end_loop
      && (!i || n > loops[i-1]));
}

export function validMatch({caseId,pid,match,rate}, video) {
  const frames = video?.loops, last = video?.game_duration_loops;
  const end = video?.result_loop ?? last;
  return !!match && video?.actual_game_render === true && !video.observer_only
    && video.fps === match.fps && video.loops_per_second === rate && String(video.player_id) === pid
    && video.width === 1280 && video.height === 360 && video.end_trimmed === false
    && video.base_url === "/api/intel/cases/"+caseId+"/matches/"+match.key+"/frames/"
    && Array.isArray(frames) && frames.length > 1 && frames.length <= 28802
    && frames[0] > 0 && frames[0] === video.first_camera_loop+1 && frames[0] === video.head_trim_loops
    && Number.isInteger(end) && end <= last && Math.abs(last/rate - match.duration_seconds) <= 1
    && (frames.at(-1) === last || (Number.isInteger(video.result_loop) && end-frames.at(-1) >= 0 && end-frames.at(-1) <= 3))
    && frames.every((n,i) => Number.isInteger(n) && (!i || (n > frames[i-1] && n-frames[i-1] <= 3)));
}

export function sampleAt(series, loop) {
  // Never borrow a measurement from later in the game or interpolate missing observations.
  return series.findLast(row => row.second * 16 <= loop && loop - row.second * 16 <= 15 * 16);
}

export function reading(sample) {
  const show = v => finite(v) ? String(v) : "—";
  return [show(sample?.food_used) + " / " + show(sample?.food_made), show(sample?.workers), show(sample?.minerals)];
}

export function clock(loop, rate) {
  const ticks = Math.floor(loop * 10 / rate);
  return Math.floor(ticks / 600) + ":" + String(Math.floor(ticks / 10) % 60).padStart(2,"0") + "." + ticks % 10;
}

// The renderer projects one unit's ground position on a specific paired frame.
// Never reuse the previous frame's sighting or attach a hidden marker to player vision.
export function frameCue(clip, loop) {
  const cue = clip?.cues?.[loop];
  if (!cue || typeof cue.hidden !== "boolean" || typeof cue.moving !== "boolean"
      || ![cue.x,cue.y].every(v => finite(v) && v >= 0 && v <= 1)
      || typeof cue.unit !== "string" || !/^[A-Za-z0-9 ]{1,48}$/.test(cue.unit)) return null;
  const unit = cue.unit.replace(/([a-z])([A-Z])/g, "$1 $2").replace(/ Flying$/, " in flight");
  return {...cue, unit};
}

export function markerAt(clip, loop, observer) {
  const cue = frameCue(clip, loop);
  return cue?.hidden && !observer ? null : cue;
}

// These are practice suggestions, never detections of an attack or an idle queue.
// Use only this player's sighting on this exact frame, even during observer review.
export function fieldAdvice(plan, clip, loop) {
  const row = sampleAt(plan.samples,loop);
  const unit = markerAt(clip,loop,false)?.unit;
  const [worker,defender,antiAir] = ({
    Protoss:["Probes","Zealot","Stalker"],
    Terran:["SCVs","Marine","Marine"],
    Zerg:["Drones","Zerglings","Queen"]
  })[plan.race] || ["workers",null,null];
  const air = /^(Banshee|Oracle|Mutalisk|Void Ray|Phoenix|Battlecruiser|Liberator|Carrier|Viking Fighter|Tempest|Brood Lord)$/i.test(unit);
  const melee = /^(Zergling|Zealot|Adept|Hellion|Reaper|Baneling)$/i.test(unit);
  const survive = air ? "Move exposed "+worker+" toward anti-air cover."
    : melee ? "Block the approach and pull "+worker+" behind your defenders."
    : unit ? "Regroup near cover. Keep a retreat path open."
    : loop < plan.rate*90 ? "Watch the entrance. Pull exposed "+worker+" back if rushed."
    : "Check the minimap. Keep a route back to your defenders.";
  const space = finite(row?.food_used) && finite(row?.food_made) && row.food_made > 0
    && row.food_used >= 0 && row.food_made < 200 && row.food_made-row.food_used <= 2;
  const build = space && plan.provider
    ? (finite(row.minerals) && row.minerals < 100 ? "Save 100 minerals for " : "Start ") +
      (plan.provider === "Overlord" ? "an " : "a ") + plan.provider + " if none is underway."
    : unit && (air || melee) && defender
      ? "If under attack and tech allows, train " + (plan.race==="Zerg" && !air ? "Zerglings" : "a "+(air ? antiAir : defender)) + "."
      : "If safe and still short on miners, train "+worker+".";
  return {survive,build};
}

export function lessonReminder(plan) {
  if (!plan.supported) return null;
  const action = plan.code === "SUPPLY_BLOCK_EXPOSURE" && plan.provider
    ? "Check for "+(plan.provider === "Overlord" ? "an " : "a ")+plan.provider+" in progress before queuing units."
    : plan.title;
  return {second:Math.floor(plan.focus*10/plan.rate)/10,action};
}

function supply(row) {
  return finite(row?.food_used) && finite(row.food_made) && row.food_made > 0
    ? row.food_used + "/" + row.food_made : null;
}

// The rail is anchored to recorded moments, independent of the playback cursor.
// Each step selects its own frame and perspective on the same clip.
export function coachLesson(plan, clip, lens) {
  const {series,focus,rate} = plan;
  const loops = clip?.loops || plan.loops;
  const at = n => clock(n,rate);
  const now = sampleAt(series,focus);
  const before = series.findLast(s => s.second*16 >= loops[0] && s.second*16 < focus);
  const after = series.find(s => s.second*16 > focus && s.second*16 <= loops.at(-1));
  const start = before ? before.second*16 : loops[0];
  const later = after ? after.second*16 : loops.at(-1);
  const step = (loop,text,observer=false) => ({loop,text,observer});
  if (lens === "economy") {
    const supplyLesson = plan.code === "SUPPLY_BLOCK_EXPOSURE" && supply(now) && now.food_used >= now.food_made;
    const observed = supply(now) ? (supply(before) ? "Supply went from " + supply(before) +
      " at " + at(start) + " to " : "Supply was ") + supply(now) + " at " + at(now.second*16) + "."
      : "No recent supply reading at this point. Use the full report for the available events.";
    const readings = [];
    if (finite(now?.workers)) readings.push(now.workers + " workers");
    if (finite(now?.minerals)) readings.push(now.minerals + " minerals");
    const evidence = !supplyLesson && readings.length
      ? "At " + at(now.second*16) + ", the replay recorded " + readings.join(" and ") + "." : observed;
    const meaning = supplyLesson ? (supply(after) && after.food_used >= after.food_made
      ? "Supply was full again at the next sample. A unit may have waited for space."
      : "Full supply can delay your next unit. Check the queue to see if it mattered here.")
      : "A single reading can hide a planned pause. Compare your spending with the next production cycle.";
    const action = supplyLesson && supply(before) && before.food_used < before.food_made && plan.provider
      ? "At " + supply(before) + ", check for " + (plan.provider === "Overlord" ? "an " : "a ") + plan.provider + " in progress. If needed, start one before the next unit."
      : plan.action;
    return {title:plan.title, intro:supplyLesson ?
      "You reached the supply cap. Check when you started adding space for the next unit." :
      "Compare the recorded resources with what you chose to build at this point.",
      steps:[step(focus,evidence),step(later,meaning),step(start,action)]};
  }

  const visible = loops.filter(n => frameCue(clip,n));
  const nearest = list => list.reduce((a,b) => Math.abs(a-focus) <= Math.abs(b-focus) ? a : b, list[0]);
  const hidden = nearest(visible.filter(n => frameCue(clip,n).hidden));
  const point = hidden ?? nearest(visible) ?? focus;
  const cue = frameCue(clip,point);
  const seenAt = nearest(visible.filter(n => !frameCue(clip,n).hidden && n <= point));
  const seen = frameCue(clip,seenAt);
  const evidence = seen ? "The player camera showed an enemy " + seen.unit + " at " + at(seenAt) + "."
    : cue ? "The observer view shows an enemy " + cue.unit + " behind fog at " + at(point) + "."
    : clip ? "These frames use the same camera position. Only the observer view removes fog of war."
    : "Only the replay timeline is available. Camera position and visibility need rendered frames.";
  const attention = lens === "attention";
  const meaning = cue?.hidden ? "The " + cue.unit + " was hidden from your side. " +
    (attention ? "You needed another source of vision to spot it." : "Moving there could have exposed your units.")
    : attention ? "A camera frame shows what was on screen. It cannot tell us what you noticed."
      : "An unseen approach can leave a base exposed. Look for a route you could cover with vision.";
  return {title:attention ? "What could you see?" : "Which approach was open?",
    intro:attention ? "Compare both views before judging a decision. Watch for information only visible with fog lifted."
      : "Check the space between your units and the nearest way in. Find a safe place to scout.",
    steps:[step(seenAt ?? point,evidence,!seen && !!cue),step(point,meaning,true),
      step(loops[0],attention ? "Before committing, check the minimap and scout the area you can’t see."
        : "Pick one approach to watch. Keep a scout there and leave a clear path back.")]};
}
