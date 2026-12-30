// The parser supplies the first qualifying window for the saved signal.
// Tracker seconds differ from the video clock.
const measures = {
  SUPPLY_BLOCK_EXPOSURE: ["Supply block", "Check whether your next supply provider was underway before production filled the cap."],
  WORKER_CONTINUITY_STALL: ["Worker count plateau", "Look for a lost worker or a planned pause before changing production."],
  MINERAL_FLOAT_EXPOSURE: ["Bank of 1,000+ minerals", "Name the planned purchase or the constraint on spending."],
  PRODUCTION_IDLE_EXPOSURE: ["Production gap", "Check which producer had an open queue and whether you could afford the next unit."],
};

export function isLessonFocus(drill) {
  // The optional HUD cue can disappear after a player change. Keep verifying
  // identity for every replay-bound duel drill.
  return Boolean(drill?.sourceCaseId && (drill.sourceDigest || drill.evidenceAnchorSecond != null || drill.lessonReminder)
    && !drill.sourceMatchup?.startsWith("3v3")
    && Object.hasOwn(measures, drill.focusCode));
}

const key = value => typeof value === "string" ? value.trim().toLowerCase() : "";
const clock = second => Math.floor(second / 60) + ":" + String(second % 60).padStart(2, "0");
const withheld = (title, detail, action) => ({status: "withheld", title, detail, action});

// Match the case API's _played_at convention for offset-free SC2 timestamps.
export function replayStamp(value) {
  const parts = /^(\d{4}-\d\d-\d\d)[T ]([01]\d|2[0-3])(:\d\d:\d\d(?:\.\d+)?)(Z|[+-]\d\d:\d\d)?$/.exec(value);
  if (!parts) return null;
  const [, day, hour, rest, zone] = parts;
  const ms = Date.parse(day + "T" + hour + rest + (zone || "Z"));
  if (!Number.isFinite(ms) || new Date(day).toISOString().slice(0, 10) !== day) return null;
  return new Date(ms).toISOString();
}

function perspective(data, caseId, pid) {
  const {analysis, manifest, learning} = data || {};
  const players = analysis?.players;
  const digest = analysis?.source?.digest_sha256;
  const facts = analysis?.analysis_by_player?.[pid]?.hard_data?.fact_envelope;
  const fp = facts?.compatibility_fingerprint;
  const mode = key(analysis?.replay?.type || analysis?.replay?.category).replaceAll(" ", "");
  if (data?.selection_authority !== "player_report" || data.selection_recovery_required
      || String(data.selected_player_pid) !== pid || String(learning?.selected_player_pid) !== pid
      || !caseId || manifest?.case_id !== caseId || !/^[a-f0-9]{64}$/.test(digest)
      || manifest.digest_sha256 !== digest || facts?.source?.digest_sha256 !== digest
      || String(facts?.player?.pid) !== pid || analysis.source.evidence_class !== "observed_replay"
      || learning?.source_evidence_class !== "observed_replay" || learning.status !== "calculated"
      || fp?.game_mode !== "1v1" || !["1v1", "1vs1", "onevone"].includes(mode)
      || !Array.isArray(players) || players.length !== 2) return null;
  const self = players.find(p => String(p?.pid) === pid);
  const other = players.find(p => String(p?.pid) !== pid);
  const name = key(self?.name);
  if (!name || /^(unknown|unreported|n\/a|player [0-9?]+)$/.test(name) || name === key(other?.name)
      || self.team == null || other?.team == null || String(self.team) === String(other.team)
      || !players.every(p => ["Terran", "Protoss", "Zerg"].includes(p.race))
      || fp.race !== self.race || facts.player.race !== self.race
      || fp.matchup !== self.race[0] + "v" + other.race[0]) return null;
  return {fp, digest, name, playedAt: replayStamp(analysis.replay?.date), signals: learning.current_first_five_signals};
}

// null means measured absence. Undefined means insufficient evidence.
function firstWindow(signals, code) {
  const evaluation = signals?.evaluations?.[code];
  if (signals?.status !== "calculated" || evaluation?.status !== "calculated"
      || signals.coverage_by_signal?.[code]?.status !== "complete") return undefined;
  const anchor = signals.anchors?.[code];
  if (evaluation.signal_present === false && !anchor) return null;
  if (evaluation.signal_present === true && anchor?.status === "calculated" && anchor.signal_code === code
      && Number.isInteger(anchor.start_second) && anchor.start_second >= 0 && anchor.start_second < 300
      && Number.isInteger(anchor.end_second) && anchor.end_second > anchor.start_second) return anchor.start_second;
}

export function lessonObservation(drill, origin, target = null) {
  const source = perspective(origin, drill.sourceCaseId, drill.playerPid);
  const code = drill.focusCode;
  const before = firstWindow(source?.signals, code);
  if (!source || source.digest !== drill.sourceDigest || !source.playedAt
      || source.playedAt !== replayStamp(drill.sourcePlayedAt)
      || source.fp.race !== drill.sourceRace || source.fp.matchup !== drill.sourceMatchup
      || source.fp.map !== drill.sourceMap || source.fp.patch !== drill.sourcePatch) {
    return withheld("Check the original lesson", "Reopen the source replay and confirm your player and saved timing.", "source");
  }
  if (!Number.isInteger(before) || before !== drill.evidenceAnchorSecond) {
    return withheld("Original timing unavailable", "The saved signal needs a matching window and complete data through 5:00 tracker time.", "source");
  }
  const [label, prompt] = measures[code];
  if (!target) return {status: "baseline", title: label + " at " + clock(before) + " tracker time",
    detail: "Try the drill. Import a later " + source.fp.matchup + " on " + source.fp.map + " (patch " + source.fp.patch + ") and select yourself."};
  const next = perspective(target, target.caseId, String(target.selected_player_pid));
  if (!next || next.name !== source.name) {
    return withheld("Check your player", "Select yourself in both 1v1 replays. Each needs the same unambiguous player name and matching replay records.", "player");
  }
  if (next.digest === source.digest) return withheld("Same replay", "Use a different game played after the original.");
  if (!next.playedAt || next.playedAt <= source.playedAt) return withheld("Later game required", "Choose a replay with a recorded play time after the original.");
  const after = firstWindow(next.signals, code);
  if (after === undefined) return withheld("Timing unavailable", "This replay lacks matching evidence for the saved measure through 5:00 tracker time.");
  const delta = after === null ? null : after - before;
  const change = after === null ? "No qualifying window appeared." : !delta ? "The timing was unchanged."
    : Math.abs(delta) + " seconds " + (delta > 0 ? "later." : "earlier.");
  const history = Date.parse(next.playedAt) < Date.parse(drill.createdAt)
    ? " This game predates the saved focus. Use it as a baseline." : "";
  return {
    status: after === null ? "not-observed" : "needs-report",
    title: label + " · " + clock(before) + " → " + (after === null ? "none" : clock(after)),
    detail: "First qualifying start through 5:00 tracker time. " + change + history + " "
      + (after === null ? "Repeat the drill in another matching game." : prompt)
      + " One comparison cannot establish improvement.",
  };
}
