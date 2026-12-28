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
  return {caseId, pid, digest, moment, rate, focus, loops, series, supported,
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
