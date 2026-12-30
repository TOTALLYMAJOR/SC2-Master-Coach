import { checkpointPlayer } from "./league-coach.js";

// Duel and team cases share tracker seconds. This is not a playback timestamp.
const SECOND = 300;
const METRICS = [
  ["workers", "Workers"],
  ["food_used", "Supply used"],
  ["food_made", "Supply cap"],
  ["minerals", "Unspent minerals"],
  ["gas", "Unspent gas"],
];
const withheld = reason => ({ status: "withheld", reason });
const known = value => typeof value === "string" && value.trim() &&
  !/^(unknown|none|n\/a|\?|not reported|unreported|player \d+)$/i.test(value.trim());

// Check the parser's label, then orient both rosters to the selected player's side.
function roster(players, player, mode) {
  const size = mode === "3v3" ? 3 : mode === "1v1" ? 1 : 0;
  if (!size || players.length !== size * 2 ||
      players.some(p => !Number.isSafeInteger(p?.pid) || p.pid < 1 ||
        !Number.isSafeInteger(p.team) || p.team < 1 ||
        !["Protoss", "Terran", "Zerg"].includes(p.race)) ||
      new Set(players.map(p => p.pid)).size !== players.length) return null;
  const teams = [...new Set(players.map(p => p.team))].sort((a,b) => a-b);
  const side = team => players.filter(p => p.team === team).map(p => p.race[0]);
  if (teams.length !== 2 || side(player.team).length !== size) return null;
  const own = side(player.team);
  const other = side(teams.find(t => t !== player.team));
  if (size === 1) return { label: own[0] + "v" + other[0], matchup: own[0] + "v" + other[0] };
  return {
    label: "3v3 · " + teams.map(t => side(t).join("")).join(" vs "),
    matchup: own.sort().join("") + " vs " + other.sort().join(""),
  };
}

function snapshot(detail, pid, label) {
  const { analysis, manifest } = detail || {};
  const source = analysis?.source;
  const digest = source?.digest_sha256;
  if (detail?.ok !== true || source?.evidence_class !== "observed_replay" ||
      source.parser !== "sc2reader" || typeof digest !== "string" || !/^[a-f0-9]{64}$/.test(digest) ||
      manifest?.digest_sha256 !== digest || manifest.case_id !== digest.slice(0,16) ||
      analysis.case?.id !== manifest.case_id)
    return withheld(label + " needs a saved, observed replay. Re-import the original file.");
  const player = checkpointPlayer(analysis, pid);
  const record = analysis.analysis_by_player?.[pid];
  if (!player || !known(player.name) || record?.pid !== player.pid)
    return withheld(label + " needs one identifiable replay player.");
  const hard = record.hard_data;
  const envelope = hard?.fact_envelope;
  const fp = envelope?.compatibility_fingerprint;
  const replay = analysis.replay;
  const lineup = roster(analysis.players, player, replay?.type);
  if (!lineup) return withheld(label + " needs a complete 1v1 or 3v3 roster with known races.");
  if (hard?.evidence_boundary?.facts !== "observed_replay" ||
      envelope?.schema_version !== "1.0" || envelope.source?.digest_sha256 !== digest ||
      envelope.source.parser !== source.parser || envelope.player?.pid !== player.pid ||
      envelope.player.race !== player.race || envelope.player.matchup !== lineup.label ||
      fp?.status !== "complete" || fp.evidence_class !== "observed_replay_with_derived_duration_bucket" ||
      fp.race !== player.race || fp.game_mode !== replay.type || fp.matchup !== lineup.label ||
      record.matchup !== lineup.label || !known(fp.map) || fp.map !== replay.map || fp.map !== manifest.map ||
      typeof fp.patch !== "string" || !/^\d+(\.\d+){2,3}$/.test(fp.patch) || fp.patch !== manifest.patch ||
      fp.patch !== (replay.patch || replay.game_version || replay.release))
    return withheld(label + " has missing or conflicting replay facts. Check the player, matchup, map and patch.");
  const exact = rows => Array.isArray(rows) ? rows.filter(row => row?.second === SECOND) : [];
  const raw = exact(record.stats);
  const normalized = exact(envelope.resource_samples);
  if (raw.length !== 1 || normalized.length !== 1 || normalized[0].evidence_class !== "observed_replay")
    return withheld(label + " needs one observed sample at 5:00 on the tracker clock.");
  const values = METRICS.map(([key]) => {
    const n = normalized[0][key];
    return n === raw[0][key] && Number.isFinite(n) && n >= 0 &&
      (key.startsWith("food_") || Number.isSafeInteger(n)) ? n : null;
  });
  return {
    caseId: manifest.case_id, name: player.name, pid: player.pid, race: player.race,
    mode: replay.type, matchup: lineup.matchup, patch: fp.patch, map: fp.map, values,
  };
}

export function compareLocalReplays(target, reference, referencePid) {
  if (target?.selection_authority !== "player_report" || !target.selected_player_pid ||
      target.selection_recovery_required)
    return withheld("Open your replay and choose “This is me” before comparing.");
  const mine = snapshot(target, target.selected_player_pid, "Your replay");
  if (mine.reason) return mine;
  const other = snapshot(reference, referencePid, "The reference");
  if (other.reason) return other;
  if (mine.caseId === other.caseId) return withheld("Choose two different replays.");
  const differences = ["mode", "race", "matchup", "patch", "map"].filter(k => mine[k] !== other[k]);
  if (differences.length)
    return withheld("Different " + differences.map(k => k + " (" + mine[k] + " vs " + other[k] + ")").join(", ") + ".");
  const rows = METRICS.map(([, label], i) => {
    const a = mine.values[i], b = other.values[i];
    return { label, mine: a, reference: b, delta: a == null || b == null ? null : Number((a-b).toFixed(2)) };
  });
  if (rows.every(r => r.delta == null)) return withheld("No shared measurements at tracker time 5:00.");
  return { status: "calculated", second: SECOND, mine, reference: other, rows };
}
