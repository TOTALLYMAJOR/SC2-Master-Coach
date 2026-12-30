import { mountCheckpoint } from "./checkpoint-view.js";
import { captureClips, clipMarkup } from "./replay-clips.js";
import { summarizeProgress, weeklyPlan } from "./team-progress.js";
import { mountBuildOrders } from "./build-orders.js";
import { isLessonFocus, lessonObservation, replayStamp } from "./lesson-followup.js";

function playerRows(players, selectedPid, app) {
  if (!Array.isArray(players) || !players.length) return '<p class="notice warn">Player metadata is unavailable for this replay.</p>';
  return `<div class="card-grid replay-player-options">${players.map((player) => {
    const isSelected = String(player.pid) === String(selectedPid || "");
    return `
    <article class="player-card ${isSelected ? "is-selected" : ""}">
      <div class="badges"><span class="badge">${app.safe(player.play_race || player.race || "Unknown")}</span><span class="badge">Player ${app.safe(player.pid ?? "?")}</span>${isSelected ? '<span class="badge good">This is me</span>' : ""}</div>
      <h2>${app.safe(player.name || player.display_name || "Unknown player")}</h2>
      <p>${app.safe(player.result || "Result unavailable")}</p>
      <button class="button ${isSelected ? "secondary" : "primary"}" data-replay-player="${app.safe(player.pid)}" ${isSelected ? 'aria-pressed="true"' : ""}>${isSelected ? "Selected player" : "This is me"}</button>
    </article>`;
  }).join("")}</div>`;
}

function selectedAnalysis(analysis, playerPid) {
  return (analysis.analysis_by_player || {})[String(playerPid)] || {};
}

function economyTimingMarkup(hard) {
  const supply = hard?.supply_blocks;
  const workers = hard?.worker_continuity;
  const minerals = hard?.mineral_exposure?.thresholds?.find((row) => row.minerals === 1000);
  const signals = [
    ["Supply block", supply?.windows?.filter((row) => row.cause_classification !== "maximum_supply_cap"), supply?.availability],
    ["Worker count plateau", workers?.stall_windows, workers?.availability],
    ["Mineral bank at 1,000+", minerals?.windows, hard?.mineral_exposure?.availability],
  ];
  const rows = signals.map(([label, windows, availability]) => {
    const early = (windows || []).filter((row) => row.start_second < 300);
    const first = early[0];
    const detail = first
      ? `${gameTime(first.start_second)}–${gameTime(Math.min(first.end_second, 300))} · ${early.length} ${early.length === 1 ? "window" : "windows"}`
      : availability === "calculated" ? "No corroborated window" : "Replay data unavailable";
    return `<li><strong>${label}</strong><span>${detail}</span></li>`;
  }).join("");
  return `<details class="replay-disclosure" id="economyTimingReview"><summary>Economy and build timing</summary>
    <div class="replay-disclosure-body"><section class="panel">
      <h2>Economy through 5:00</h2><ul class="list-stack build-timings">${rows}</ul>
      <p>Worker count and mineral bank reflect replay samples. Check the game context before changing the build.</p>
      <h2>Compare build timing</h2><div id="replayBuildOrders"></div>
    </section></div>
  </details>`;
}

function evidenceMoments(analysis, playerPid, app) {
  const byPlayer = analysis.analysis_by_player || {};
  const first = byPlayer[String(playerPid)] || {};
  const candidates = [];
  const build = first.build || first.build_order || first.buildOrder || [];
  if (Array.isArray(build)) {
    build.slice(0, 8).forEach((row) => candidates.push({
      time: row.time || row.timestamp || row.game_time || "—",
      title: row.action || row.name || row.unit || row.structure || "Build event",
      detail: row.reason || row.detail || row.type || "Observed replay event",
    }));
  }
  const moments = first.critical_moments || first.criticalMoments || analysis.critical_moments || [];
  if (Array.isArray(moments)) {
    moments.slice(0, 6).forEach((row) => candidates.push({
      time: row.time || row.timestamp || "—",
      title: row.title || row.label || "Decision moment",
      detail: row.explanation || row.detail || row.reason || "Calculated replay moment",
    }));
  }
  if (!candidates.length) return '<p class="notice warn">This replay parser result does not yet expose structured timeline events for the Master Intel route.</p>';
  return `<div class="timeline">${candidates.slice(0, 10).map((row) => `
    <div class="timeline-row"><time>${app.safe(row.time)}</time><div><strong>${app.safe(row.title)}</strong><small>${app.safe(row.detail)}</small></div></div>`).join("")}</div>`;
}

function gameTime(second) {
  const value = Math.max(0, Number(second) || 0);
  return `${Math.floor(value / 60)}:${String(Math.floor(value % 60)).padStart(2, "0")}`;
}

function normalizedText(value) {
  return String(value || "").trim().toLowerCase();
}

function isKnownComparisonValue(value) {
  const normalized = normalizedText(value);
  return Boolean(normalized) && !new Set(["unknown", "unreported", "none", "n/a", "not reported"]).has(normalized);
}

function declaredMatch(values, target) {
  if (!target || !Array.isArray(values) || !values.length) return null;
  const normalizedTarget = normalizedText(target);
  return values.some((value) => normalizedText(value) === normalizedTarget);
}

export function replayPatch(analysis, manifest = null, fingerprint = null) {
  return fingerprint?.patch
    || analysis?.replay?.game_version
    || analysis?.replay?.patch
    || analysis?.replay?.version
    || analysis?.replay?.release
    || manifest?.patch
    || "";
}

export function referenceReadiness(analysis, replayPlayerPid, players, app, manifest = null) {
  const first = selectedAnalysis(analysis, replayPlayerPid);
  const fingerprint = first.hard_data?.fact_envelope?.compatibility_fingerprint || {};
  const replayPlayer = (analysis.players || []).find((player) => String(player.pid) === String(replayPlayerPid)) || {};
  const race = fingerprint.race || replayPlayer.play_race || replayPlayer.race || "";
  const matchup = fingerprint.matchup || first.matchup || "";
  const patch = replayPatch(analysis, manifest, fingerprint);

  const candidates = (Array.isArray(players) ? players : []).map((player) => {
    const raceMatch = race ? normalizedText(player.race) === normalizedText(race) : null;
    const matchupMatch = declaredMatch(player.coverage?.matchups, matchup);
    const patchMatch = declaredMatch(player.patch_coverage, patch);
    const checks = [raceMatch, matchupMatch, patchMatch];
    const state = checks.every((check) => check === true)
      ? "ready"
      : checks.some((check) => check === false)
        ? "blocked"
        : "incomplete";
    return { player, state, raceMatch, matchupMatch, patchMatch };
  }).sort((left, right) => ({ ready: 0, incomplete: 1, blocked: 2 }[left.state] - ({ ready: 0, incomplete: 1, blocked: 2 }[right.state])));

  const readyCount = candidates.filter((candidate) => candidate.state === "ready").length;
  const value = (raw) => raw || "Not reported";
  const checkBadge = (label, result) => `<span class="badge ${result === true ? "good" : result === false ? "danger" : "warn"}">${label}: ${result === true ? "match" : result === false ? "mismatch" : "not declared"}</span>`;
  const candidateRows = candidates.length
    ? candidates.slice(0, 6).map(({ player, state, raceMatch, matchupMatch, patchMatch }) => `
      <article class="reference-candidate is-${state}">
        <div class="reference-candidate-copy">
          <div class="badges"><span class="badge ${state === "ready" ? "good" : state === "blocked" ? "danger" : "warn"}">${state === "ready" ? "Basic context match" : state === "blocked" ? "Context mismatch" : "Evidence incomplete"}</span>${player.synthetic ? '<span class="badge warn">Synthetic</span>' : ""}</div>
          <h3>${app.safe(player.display_name)}</h3>
          <p>${app.safe(player.pack_title)} · ${app.safe(player.identity_label)} identity</p>
        </div>
        <div class="reference-checks" aria-label="Compatibility checks">
          ${checkBadge("Race", raceMatch)}
          ${checkBadge("Matchup", matchupMatch)}
          ${checkBadge("Patch", patchMatch)}
        </div>
        <a class="button secondary" href="#/player/${encodeURIComponent(player.player_id)}">Inspect evidence</a>
      </article>`).join("")
    : '<div class="empty-state"><strong>No local reference records.</strong><p>Import a player pack to evaluate race, matchup, and patch readiness. Practice can still proceed from replay-local evidence.</p><a class="button secondary" href="#/players">Open player library</a></div>';

  return `<section class="panel reference-readiness ${readyCount ? "is-ready" : "is-limited"}">
    <header class="panel-head">
      <div><span class="eyebrow">Contextual reference gate</span><h2>Reference readiness</h2><p>Local player records are checked against the selected replay before they can inform practice context.</p></div>
      <span class="badge ${readyCount ? "good" : "warn"}">${readyCount ? `${readyCount} candidate${readyCount === 1 ? "" : "s"}` : "No complete candidate"}</span>
    </header>
    <div class="reference-fingerprint" aria-label="Replay compatibility fingerprint">
      <div><span>Race</span><strong>${app.safe(value(race))}</strong></div>
      <div><span>Matchup</span><strong>${app.safe(value(matchup))}</strong></div>
      <div><span>Patch</span><strong>${app.safe(value(patch))}</strong></div>
    </div>
    <div class="reference-list">${candidateRows}</div>
    <div class="reference-gate notice warn">
      <strong>${readyCount ? "A basic context match is available; calculated comparison is still withheld." : "Reference comparison is not ready."}</strong>
      <span>Race, matchup, and patch are only a first gate. Map, five-minute evidence coverage, provenance-backed calculations, and master-performance comparison remain unavailable.</span>
    </div>
  </section>`;
}

function hardDataPanel(analysis, playerPid, app, learning) {
  const first = selectedAnalysis(analysis, playerPid);
  const hard = first.hard_data;
  if (!hard) return `<section class="panel"><p class="notice warn">Normalized hard-data analysis is unavailable for this stored case. Re-import the replay with the current parser.</p></section>`;
  const envelope = hard.fact_envelope || {};
  const coverage = envelope.coverage || {};
  const fingerprint = envelope.compatibility_fingerprint || {};
  const worker = hard.worker_continuity || {};
  const mineral1000 = (hard.mineral_exposure?.thresholds || []).find((row) => row.minerals === 1000) || {};
  const supply = hard.supply_blocks || {};
  const production = hard.production_utilization || {};
  const earliest = hard.earliest_signal || {};
  const decision = hard.decision_context || {};
  const decisionAvailable = Boolean(hard.decision_context);
  const commitments = decision.commitment_windows || [];
  const expansions = decision.expansion_reviews || [];
  const attention = decision.attention_debt || {};
  const repetitions = decision.repeated_phase_failures?.within_replay || [];
  const productionValue = production.availability === "calculated"
    ? `${app.safe(production.utilization_percent)}%`
    : "Withheld";
  const earliestValue = earliest.status === "calculated"
    ? `${gameTime(earliest.second)} · ${String(earliest.code || "signal").replaceAll("_", " ")}`
    : "No qualifying signal";
  const commitmentText = decisionAvailable
    ? `${app.safe(commitments.length)} commitment windows reconstructed from conservative observation proxies.`
    : "Unavailable for this stored case; re-import with the current observation pipeline.";
  const expansionText = !decisionAvailable
    ? "Unavailable for this stored case."
    : expansions.length
      ? `First expansion evidence grade ${app.safe(expansions[0].scouting_evidence_grade)}; strategic safety remains withheld without matchup policy.`
      : "No expansion commitment was available for grading.";
  const attentionText = attention.availability === "calculated"
    ? `${app.safe(attention.windows?.length || 0)} camera, selection, or command gaps exceeded ${app.safe(attention.gap_threshold_seconds || 20)} seconds.`
    : "Withheld because complete camera, selection, or command timeline rows are unavailable.";
  const repetitionText = decisionAvailable
    ? `${app.safe(repetitions.length)} within-replay repeated signatures; cross-replay recurrence remains withheld until a compatible case cohort exists.`
    : "Unavailable for this stored case; cross-replay recurrence remains withheld.";
  const macro = learning?.personal_macro_fingerprint?.features || {};
  const opponent = learning?.opponent_behavior_fingerprint || {};
  const cohort = learning?.compatible_cohort || {};
  const recurring = learning?.recurring_first_five_signature || {};
  const correction = learning?.one_priority_correction || {};
  const recurringText = recurring.status === "calculated"
    ? `${app.safe(recurring.signals?.length || 0)} recurring first-five-minute signatures across ${app.safe(cohort.cohort_games_including_target || 0)} compatible games.`
    : "Withheld until at least two strictly compatible games exist.";
  return `<section class="panel">
    <header class="panel-head"><div><h2>Normalized hard data</h2><p>Replay facts are normalized once; derived durations preserve their sample coverage and never claim intent.</p></div><span class="badge">Schema ${app.safe(hard.schema_version || "?")}</span></header>
    <div class="summary-grid">
      <article class="summary-card"><span>Worker continuity</span><strong>${app.safe(worker.segments?.length || 0)} segments</strong><small>${app.safe(coverage.resource_sample_count || 0)} observed samples · 1s RLE map</small></article>
      <article class="summary-card"><span>Minerals ≥1,000</span><strong>${app.safe(mineral1000.total_exposure_seconds || 0)}s</strong><small>derived exposure, not presumed waste</small></article>
      <article class="summary-card"><span>Supply blocks</span><strong>${app.safe(supply.windows?.length || 0)}</strong><small>${app.safe(supply.total_exposure_seconds || 0)}s production-delay exposure</small></article>
      <article class="summary-card"><span>Production utilization</span><strong style="font-size:19px">${productionValue}</strong><small>${production.availability === "calculated" ? "explicit producer cycles" : "producer-cycle facts unavailable"}</small></article>
    </div>
    <div class="status-grid" style="margin-top:16px">
      <div class="notice"><strong>Earliest local signal</strong><br>${app.safe(earliestValue)}<br><small>Not a master-reference divergence claim.</small></div>
      <div class="notice"><strong>Compatibility fingerprint</strong><br>${app.safe(fingerprint.race || "?")} · ${app.safe(fingerprint.matchup || "?")} · ${app.safe(fingerprint.patch || "?")} · ${app.safe(fingerprint.map || "?")}<br><small>${app.safe(fingerprint.status || "incomplete")}</small></div>
    </div>
    <div class="list-stack" style="margin-top:16px">
      <div class="evidence-row"><div><strong>Information before commitments</strong><small>${commitmentText}</small></div><span class="badge">${decisionAvailable ? "Derived" : "Unavailable"}</span></div>
      <div class="evidence-row"><div><strong>Expansion evidence coverage</strong><small>${expansionText}</small></div><span class="badge warn">Safety withheld</span></div>
      <div class="evidence-row"><div><strong>Attention-debt proxy</strong><small>${attentionText}</small></div><span class="badge">${attention.availability === "calculated" ? "Proxy" : "Withheld"}</span></div>
      <div class="evidence-row"><div><strong>Repeated phase signatures</strong><small>${repetitionText}</small></div><span class="badge">Local only</span></div>
      <div class="evidence-row"><div><strong>Decision quality versus outcome</strong><small>Outcome is reported separately. Reasonableness is withheld without exact information state and an applicable matchup policy.</small></div><span class="badge warn">No hindsight verdict</span></div>
    </div>
    <header class="panel-head" style="margin-top:20px"><div><h3>Learning fingerprint</h3><p>Win/loss and opponent intent are excluded from these vectors.</p></div><span class="badge">Strict cohort</span></header>
    <div class="list-stack">
      <div class="evidence-row"><div><strong>Personal macro fingerprint</strong><small>Workers at 5:00: ${app.safe(macro.workers_at_5_minutes ?? "unavailable")} · Supply-block exposure: ${app.safe(macro.supply_block_exposure_first_5_minutes ?? "unavailable")}s · Result excluded.</small></div><span class="badge">Behavior only</span></div>
      <div class="evidence-row"><div><strong>Opponent behavior fingerprint</strong><small>${opponent.status === "calculated" ? "Observed economy, expansion, resource, and attention features are available." : "Opponent normalized facts are unavailable."} Intent is not inferred.</small></div><span class="badge">No intent</span></div>
      <div class="evidence-row"><div><strong>Compatible cohort</strong><small>${app.safe(cohort.compatible_prior_games || 0)} prior games match race, matchup, patch, and map with comparable first-five-minute evidence coverage.</small></div><span class="badge">${app.safe(cohort.status || "Withheld")}</span></div>
      <div class="evidence-row"><div><strong>Recurring first-five signature</strong><small>${recurringText}</small></div><span class="badge">${app.safe(recurring.status || "Withheld")}</span></div>
      <div class="evidence-row"><div><strong>One priority correction</strong><small>${app.safe(correction.action || correction.reason || "No supported correction signal was available.")}</small></div><span class="badge warn">${app.safe(correction.status || "Withheld")}</span></div>
    </div>
  </section>`;
}

const CORRECTION_PRESENTATION = {
  WORKER_CONTINUITY_STALL: {
    id: "worker-continuity-five",
    title: "Protect worker growth for five minutes",
    target: "Keep intended worker growth moving through 5:00 and name the cause of any plateau.",
    measure: "Next replay review finds no unexplained worker-count plateau before 5:00",
  },
  MINERAL_FLOAT_EXPOSURE: {
    id: "spend-cycle-five",
    title: "Run one five-minute spend cycle",
    target: "When minerals cross 1,000, name whether the bank is planned and choose the next commitment or constraint response.",
    measure: "Every 1,000-mineral crossing has a reported plan or constraint and a next response",
  },
  SUPPLY_BLOCK_EXPOSURE: {
    id: "supply-headroom-five",
    title: "Protect supply headroom for five minutes",
    target: "Start the next supply provider before the following production cycle reaches zero free supply.",
    measure: "Start the next provider before production reaches zero free supply",
  },
  PRODUCTION_IDLE_EXPOSURE: {
    id: "production-cadence-five",
    title: "Rehearse one repeatable production cadence",
    target: "Cycle through available producers before adding build complexity.",
    measure: "Next replay contains no explicit 30-second producer gap before 5:00",
  },
};

export function correctionDrill(analysis, caseId, playerPid, learning, manifest) {
  const correction = learning?.one_priority_correction || {};
  const presentation = CORRECTION_PRESENTATION[correction.code];
  const evidenceClass = analysis?.source?.evidence_class || learning?.source_evidence_class || "unknown";
  if (!presentation || correction.status !== "provisional" || evidenceClass !== "observed_replay" || correction.evidence_anchor?.status !== "calculated") return null;
  const player = (analysis.players || []).find((row) => String(row.pid) === String(playerPid));
  const team = learning?.team_matchup;
  if (team && String(learning.selected_player_pid) !== String(playerPid)) return null;
  const opponent = !team && (analysis.players || []).find((row) => String(row.pid) !== String(playerPid));
  const playerAnalysis = selectedAnalysis(analysis, playerPid);
  const fingerprint = playerAnalysis.hard_data?.fact_envelope?.compatibility_fingerprint || {};
  const replayName = analysis.replay?.map || analysis.replay?.display_name || `Local replay ${caseId}`;
  const review = team && teamOpeningReview(analysis, learning);
  if (team && !review) return null;
  return {
    id: presentation.id,
    title: correction.title || presentation.title,
    target: review?.drill || correction.target || presentation.target,
    why: review?.drill ? `${correction.action} ${review.recovery} Queue idle time and the reason for the timing are unknown. ${review.tradeoff}`.trim()
      : `${correction.action} This remains a bounded practice hypothesis, not an expert-validated verdict.`,
    source: `${player?.name || `Player ${playerPid}`} in ${replayName} · ${correction.selection_basis || "local replay signal"}`,
    sourceLabel: `${player?.name || `Player ${playerPid}`} · ${replayName}`,
    measure: correction.measure || presentation.measure,
    scenario: team ? "Next 3v3 game · review your own opening" : "Next comparable 1v1 practice game",
    evidenceStatus: "provisional",
    sourceEvidenceClass: "observed_replay",
    evidenceAnchorStatus: "calculated",
    sourceCaseId: String(caseId),
    playerPid: String(playerPid),
    sourceRace: fingerprint.race || player?.play_race || player?.race || "Unknown",
    opponentRace: team ? null : opponent?.play_race || opponent?.race || "Unknown",
    sourceMatchup: team || fingerprint.matchup || playerAnalysis.matchup || "Unknown",
    sourcePatch: replayPatch(analysis, manifest, fingerprint) || "Unknown",
    sourceMap: fingerprint.map || analysis.replay?.map || "Unknown",
    sourceDigest: analysis.source?.digest_sha256 || playerAnalysis.hard_data?.fact_envelope?.source?.digest_sha256 || manifest?.digest_sha256 || null,
    sourcePlayedAt: analysis.replay?.date || manifest?.played_at || null,
    evidenceAnchorSecond: Number(correction.evidence_anchor?.start_second || 0),
    type: "execution_drill",
    focusCode: correction.code,
    successCriterion: correction.measure || presentation.measure,
  };
}

function teamPerspective(analysis, pid, learning) {
  if (!learning?.three_v_three_eligibility?.eligible || learning.status !== "calculated"
      || String(learning.selected_player_pid) !== String(pid)
      || analysis?.source?.evidence_class !== "observed_replay") return null;
  const players = analysis.players || [];
  const self = players.find(p => String(p.pid) === String(pid));
  const envelope = selectedAnalysis(analysis, pid).hard_data?.fact_envelope;
  const digest = analysis.source.digest_sha256;
  if (!digest || envelope?.source?.digest_sha256 !== digest || String(envelope?.player?.pid) !== String(pid)
      || !isKnownComparisonValue(self?.name) || players.some(p => !["Terran", "Protoss", "Zerg"].includes(p.race))) return null;
  const side = own => players.filter(p => (p.team === self.team) === own).map(p => p.race[0]).sort().join("");
  return { name: self.name, digest, lineup: side(true) + " vs " + side(false) };
}

const teamSignals = {
    WORKER_CONTINUITY_STALL: ["Worker count plateau", "Check for worker losses, a planned pause or a gap in worker production."],
    SUPPLY_BLOCK_EXPOSURE: ["Supply block", "Check when you started the next supply provider."],
    MINERAL_FLOAT_EXPOSURE: ["Mineral bank at 1,000+", "Check whether you were saving for a purchase or unable to spend."],
};

function teamObservation(code, original, evaluation) {
  const timing = anchor => anchor?.status === "calculated" && anchor.signal_code === code
    && Number.isFinite(anchor.start_second) && anchor.start_second >= 0 && anchor.start_second < 300
    && Number.isFinite(anchor.end_second) && anchor.end_second > anchor.start_second
    ? `${gameTime(anchor.start_second)}–${gameTime(Math.min(300, anchor.end_second))}` : null;
  const before = timing(original);
  const after = timing(evaluation.evidence_anchor);
  if (!teamSignals[code] || !before || Boolean(after) !== evaluation.signal_present) {
    return { status: "withheld", title: "Timing unavailable", detail: "The replay evidence could not be matched to this drill." };
  }
  const [label, prompt] = teamSignals[code];
  return after
    ? { status: "needs-report", title: `${label} appeared again`, detail: `Original game ${before}. This game ${after}. ${prompt}` }
    : { status: "not-observed", title: `${label} did not recur before 5:00`, detail: `Original game ${before}. No qualifying window in this opening. Repeat the drill to see whether the pattern holds.` };
}

export function replayFollowup(analysis, caseId, playerPid, learning, activeDrill, manifest = null, origin = null, selectionAuthority = null) {
  if (!activeDrill?.focusCode || !activeDrill.sourceCaseId || String(activeDrill.sourceCaseId) === String(caseId)) return null;
  if (!playerPid || analysis?.source?.evidence_class !== "observed_replay") return { status: "withheld", title: "Follow-up withheld", detail: "Select your identity in an observed replay before evaluating this practice target." };
  const selected = selectedAnalysis(analysis, playerPid);
  const fingerprint = selected.hard_data?.fact_envelope?.compatibility_fingerprint || {};
  const team = activeDrill.sourceMatchup?.startsWith("3v3");
  let matchup = ["matchup", activeDrill.sourceMatchup, fingerprint.matchup || selected.matchup];
  if (team) {
    const mode = normalizedText(analysis.replay?.type || analysis.replay?.category).replaceAll(" ", "");
    if (mode && !["3v3", "3vs3"].includes(mode)) {
      return { status: "withheld", title: "This drill needs a 3v3 replay", detail: "Import a later 3v3 and select your player. Your current drill stays active." };
    }
    const prior = teamPerspective(origin?.analysis, activeDrill.playerPid, origin?.learning);
    const current = teamPerspective(analysis, playerPid, learning);
    if (!prior || origin.selection_authority !== "player_report" || String(origin.selected_player_pid) !== String(activeDrill.playerPid)
        || origin.manifest?.case_id !== activeDrill.sourceCaseId || prior.digest !== activeDrill.sourceDigest
        || origin.learning.one_priority_correction?.code !== activeDrill.focusCode) {
      return { status: "withheld", action: "source", title: "Check the original drill", detail: "Open the original 3v3 and confirm the player and practice target." };
    }
    if (analysis.source.digest_sha256 === prior.digest) {
      return { status: "withheld", title: "Same replay as the original drill", detail: "Import a different 3v3 played after the original game." };
    }
    if (!current) {
      return { status: "withheld", title: "3v3 evidence incomplete", detail: learning?.reason || "Check that both teams have three known races and your replay includes personal data through 5:00." };
    }
    if (normalizedText(prior.name) !== normalizedText(current.name)) {
      return { status: "withheld", action: "player", title: "Different player selected", detail: `Your drill is for ${prior.name}. This replay has ${current.name} selected. Check which player is you.` };
    }
    matchup = ["team races", prior.lineup, current.lineup];
  } else if (learning?.team_matchup) {
    return { status: "withheld", title: "Different game mode", detail: "A 3v3 cannot evaluate a duel target." };
  }
  const required = [
    ["race", activeDrill.sourceRace, fingerprint.race],
    matchup,
    ["patch", activeDrill.sourcePatch, replayPatch(analysis, manifest, fingerprint)],
    ["map", activeDrill.sourceMap, fingerprint.map],
  ];
  const mismatches = required.filter(([, expected, actual]) => !isKnownComparisonValue(expected) || !isKnownComparisonValue(actual) || normalizedText(expected) !== normalizedText(actual));
  if (team && mismatches.length) {
    const value = text => isKnownComparisonValue(text) ? text : "unknown";
    const differences = mismatches.map(([label, expected, actual]) =>
      `${label} (${value(expected)} → ${value(actual)})`).join(", ");
    return { status: "withheld", title: "Different 3v3 conditions", detail: `Original game → this game: ${differences}. Use a later replay matching the original conditions.` };
  }
  if (mismatches.length) return { status: "withheld", title: "Not a comparable follow-up", detail: `Different or missing ${mismatches.map(([label]) => label).join(", ")}. Keep this replay separate from the active target's evidence.` };
  if (isLessonFocus(activeDrill)) {
    return lessonObservation(activeDrill, origin, {
      analysis, caseId, manifest, learning, selected_player_pid: playerPid, selection_authority: selectionAuthority,
    });
  }
  const sourcePlayedAt = Date.parse(activeDrill.sourcePlayedAt || "");
  const targetPlayedAt = Date.parse(analysis.replay?.date || manifest?.played_at || "");
  if (!Number.isFinite(sourcePlayedAt) || !Number.isFinite(targetPlayedAt)) {
    return { status: "withheld", title: "Follow-up chronology unavailable", detail: "Both replay-played timestamps are required before this case can be treated as a later attempt." };
  }
  if (targetPlayedAt <= sourcePlayedAt) {
    return { status: "withheld", title: "Not a later replay", detail: "This replay was played before or at the same time as the source replay, so it cannot evaluate the later practice attempt." };
  }
  const current = learning?.current_first_five_signals || {};
  if (current.status !== "calculated") return { status: "withheld", title: "Five-minute follow-up incomplete", detail: current.reason || "Replay coverage does not reach the observation boundary." };
  const evaluation = current.evaluations?.[activeDrill.focusCode];
  if (!evaluation || evaluation.status !== "calculated" || typeof evaluation.signal_present !== "boolean") {
    return { status: "withheld", title: "Follow-up evidence unavailable", detail: evaluation?.reason || "This replay does not expose the facts required to evaluate the active target." };
  }
  if (team) {
    const result = teamObservation(activeDrill.focusCode, origin.learning.one_priority_correction.evidence_anchor, evaluation);
    if (result.status === "needs-report" && activeDrill.focusCode === "WORKER_CONTINUITY_STALL") {
      const review = teamOpeningReview(analysis, learning, evaluation.evidence_anchor);
      if (review?.recovery) {
        result.detail += " " + review.recovery;
        result.recovery = review.recovery;
      }
    }
    return result;
  }
  const signalPresent = evaluation.signal_present;
  if (activeDrill.focusCode === "MINERAL_FLOAT_EXPOSURE") return signalPresent
    ? { status: "needs-report", title: "Threshold exposure observed", detail: "The replay shows a qualifying mineral-bank window, but only you can report whether it was planned and what constrained spending." }
    : { status: "not-observed", title: "Threshold did not occur", detail: "This replay cannot evaluate the plan-or-constraint response because the qualifying mineral-bank trigger was not observed." };
  if (activeDrill.focusCode === "SUPPLY_BLOCK_EXPOSURE" && !signalPresent) {
    return { status: "not-observed", title: "Supply-block signal not observed", detail: "No qualifying supply-block window appears before 5:00. The replay does not prove when the next provider was started relative to the planned production cycle, so the full practice criterion remains unevaluated." };
  }
  if (signalPresent && ["WORKER_CONTINUITY_STALL", "PRODUCTION_IDLE_EXPOSURE"].includes(activeDrill.focusCode)) {
    return { status: "needs-report", title: "Replay signal needs your report", detail: "The targeted replay signal appears before 5:00. Report whether the interruption was deliberate or explained before judging the full practice criterion." };
  }
  return signalPresent
    ? { status: "missed", title: "Replay criterion not met", detail: `The same ${activeDrill.focusCode.replaceAll("_", " ").toLowerCase()} signal appears before 5:00.` }
    : { status: "met", title: "Replay criterion met once", detail: "The targeted first-five-minute signal is absent in this comparable replay. This is one observed follow-up, not proof of causality or durable improvement." };
}

function followupMarkup(result, activeDrill, app) {
  if (!result) return "";
  const tone = result.status === "met" ? "good" : result.status === "missed" ? "danger" : "warn";
  const label = result.status === "met" ? "Observed once" : result.status === "missed" ? "Signal recurred" : result.status === "needs-report" ? (activeDrill.sourceMatchup?.startsWith("3v3") ? "Review context" : "Player report required") : result.status === "not-observed" ? "Trigger absent" : "Withheld";
  const action = result.action === "source"
    ? `<a class="button secondary" href="#/replay/${encodeURIComponent(activeDrill.sourceCaseId)}">Open original replay</a>`
    : result.action === "player"
      ? '<button class="button secondary" id="reviewPlayerSelection" aria-controls="replayPlayerDetails">Check player selection</button>'
      : '<a class="button secondary" href="#/practice">Open practice loop</a>';
  return `<section class="panel coach-read replay-followup"><header class="panel-head"><div><span class="eyebrow">Active-drill replay follow-up</span><h2>${app.safe(result.title)}</h2><p>${app.safe(result.detail)}</p></div><span class="badge ${tone}">${label}</span></header><div class="evidence-row"><div><strong>${app.safe(activeDrill.title)}</strong><small>Source case ${app.safe(activeDrill.sourceCaseId)} · current case evaluated only when race, matchup, patch, map, and five-minute coverage align.</small></div>${action}</div></section>`;
}

const AUTOPSY_ASSETS = {
  player: "/master-intel/assets/replay-autopsy-pov.png",
  truth: "/master-intel/assets/replay-autopsy-truth.png",
};

function replayAutopsyModel(analysis, learning) {
  const correction = learning?.one_priority_correction || {};
  const anchor = correction.evidence_anchor || {};
  const observed = analysis?.source?.evidence_class === "observed_replay";
  const hasWindow = anchor.status === "calculated" && Number.isInteger(anchor.start_second)
    && Number.isInteger(anchor.end_second) && anchor.start_second >= 0
    && anchor.end_second >= anchor.start_second && anchor.end_second <= 300;
  const windowLabel = !hasWindow ? "Timing unavailable" : [
    gameTime(anchor.start_second),
    ...(anchor.end_second > anchor.start_second ? [gameTime(anchor.end_second)] : []),
  ].join("–");
  const ranking = correction.selection_rationale || {};
  const hasRecurrence = Number.isInteger(ranking.recurring_games)
    && Number.isInteger(ranking.observable_cohort_games) && ranking.observable_cohort_games >= 2
    && ranking.recurring_games >= 2 && ranking.recurring_games <= ranking.observable_cohort_games;
  return {
    startSecond: hasWindow ? anchor.start_second : null,
    endSecond: hasWindow ? anchor.end_second : null,
    windowLabel,
    title: correction.title || "No supported practice target",
    action: correction.action || correction.reason || learning?.reason || "Inspect the replay evidence when available.",
    signal: correction.measurement?.replay_observed_component || "",
    unknown: correction.measurement?.player_report_component || "Player intent requires a player report.",
    hasRecurrence,
    recurrence: hasRecurrence
      ? `Seen in ${ranking.recurring_games} of ${ranking.observable_cohort_games} comparable games where this signal was measurable.`
      : "No recurring pattern established.",
    practiceFit: correction.practice_fit === "direct_cue" ? "One direct practice cue"
      : correction.practice_fit === "review_cause" ? "Review the cause before changing the routine" : "",
    observed,
  };
}

export function replayStatsAt(samples, second) {
  const usable = samples.filter((row) => row?.evidence_class === "observed_replay"
    && Number.isInteger(row.second) && row.second >= 0);
  const snapshot = Number.isFinite(second) ? usable.reduce((closest, row) => {
    const distance = Math.abs(row.second - second);
    if (distance > 15) return closest;
    const closestDistance = closest ? Math.abs(closest.second - second) : Infinity;
    return distance < closestDistance || (distance === closestDistance && row.second < closest.second) ? row : closest;
  }, null) : null;
  const average = (field) => {
    const opening = usable.filter((row) => row.second <= 300 && Number.isFinite(row[field]));
    if (opening.length < 2) return null;
    return {
      value: opening.reduce((total, row) => total + row[field], 0) / opening.length,
      count: opening.length,
      from: Math.min(...opening.map((row) => row.second)),
      to: Math.max(...opening.map((row) => row.second)),
    };
  };
  return { snapshot, minerals: average("minerals"), gas: average("gas") };
}

function replayStatsMarkup(samples, second) {
  const { snapshot, minerals, gas } = replayStatsAt(samples, second);
  const number = (value) => Number.isFinite(value)
    ? value.toLocaleString("en", { maximumFractionDigits: 1 })
    : "—";
  const averageLine = (label, average) => average
    ? `<li><strong>${label} ${number(average.value)}</strong> · ${average.count} samples · ${gameTime(average.from)}–${gameTime(average.to)}</li>`
    : `<li>${label} · Fewer than two recorded samples</li>`;
  return `<section id="autopsyStatsPanel" class="autopsy-stats" aria-label="Replay stats" hidden>
    ${snapshot ? `<strong>Tracker sample at ${gameTime(snapshot.second)}</strong>
      <dl>
        <div><dt>Unspent minerals / gas</dt><dd>${number(snapshot.minerals)} / ${number(snapshot.gas)}</dd></div>
        <div><dt>Workers</dt><dd>${number(snapshot.workers)}</dd></div>
        <div><dt>Supply used / cap</dt><dd>${number(snapshot.food_used)} / ${number(snapshot.food_made)}</dd></div>
        <div><dt>Army value (minerals / gas)</dt><dd>${number(snapshot.army_minerals)} / ${number(snapshot.army_vespene)}</dd></div>
      </dl>
      <small>— indicates an unavailable value.</small>`
    : "<strong>No nearby replay sample</strong>"}
    <p class="autopsy-stats-heading">Opening bank averages · tracker time</p>
    <ul>${averageLine("Minerals", minerals)}${averageLine("Gas", gas)}</ul>
  </section>`;
}

export function teamEconomyTimeline(analysis, learning) {
  const pid = learning?.selected_player_pid;
  const player = selectedAnalysis(analysis, pid);
  const envelope = player.hard_data?.fact_envelope;
  if (!pid || !learning?.three_v_three_eligibility?.eligible || learning.status !== "calculated"
      || analysis.source?.evidence_class !== "observed_replay" || !analysis.source.digest_sha256
      || envelope?.source?.digest_sha256 !== analysis.source.digest_sha256
      || String(envelope.player?.pid) !== String(pid)) return null;
  const moments = new Map();
  function moment(second) {
    if (!moments.has(second)) moments.set(second, { second, deaths: [] });
    return moments.get(second);
  }
  const opening = second => Number.isInteger(second) && second >= 0 && second <= 300;
  for (const sample of envelope.resource_samples || []) {
    if (opening(sample.second) && sample.evidence_class === "observed_replay") moment(sample.second).sample = sample;
  }
  const deathsAvailable = Array.isArray(player.opening_worker_deaths);
  if (deathsAvailable) {
    for (const event of player.opening_worker_deaths) {
      if (opening(event?.second) && String(event.owner_pid) === String(pid)
          && ["SCV", "Drone", "Probe"].includes(event.unit_type)) moment(event.second).deaths.push(event.unit_type);
    }
  }
  return { deathsAvailable, rows: [...moments.values()].sort((a, b) => a.second - b.second) };
}

export function openingPatterns(starts, players) {
  if (!Array.isArray(starts) || !Array.isArray(players)) return [];
  const sequences = {
    Zerg: [["Hatchery", "SpawningPool"], ["SpawningPool", "Hatchery"]],
    Protoss: [["Forge", "PhotonCannon"], ["Gateway", "Nexus"]],
    Terran: [["Barracks", "Barracks", "Factory"], ["Factory", "Starport"], ["Barracks", "CommandCenter"]],
  };
  const structures = new Set(Object.values(sequences).flat(2));
  const patterns = [];
  for (const player of players) {
    const pid = player?.pid;
    if (!Number.isInteger(pid) || pid <= 0 || players.filter(p => p?.pid === pid).length !== 1
        || typeof player.race !== "string" || !Object.hasOwn(sequences, player.race)) continue;
    const rules = sequences[player.race];
    const allowed = new Set(rules.flat());
    const rows = starts.filter(row => row?.pid === pid && structures.has(row.unit));
    if (!rows.length || !["self", "ally", "opponent"].includes(rows[0].side)
        || rows.some(row => row.side !== rows[0].side || !allowed.has(row.unit)
          || !Number.isInteger(row.second) || row.second <= 0 || row.second > 300)) continue;

    // Only compare the first recorded starts. Repeated timestamps cannot prove two buildings.
    const byUnit = new Map([...allowed].map(unit => [unit, []]));
    for (const { unit, second } of rows.sort((a, b) => a.second - b.second)) {
      const seconds = byUnit.get(unit);
      if (seconds.at(-1) !== second) seconds.push(second);
    }
    for (const rule of rules) {
      const times = rule.map((unit, i) => byUnit.get(unit)[i - rule.indexOf(unit)]);
      if (!times.every((second, i) => second !== undefined && (!i || second > times[i - 1]))) continue;
      const label = rule.length === 3 ? "Two Barracks before Factory"
        : `${structureName(rule[0])} before ${structureName(rule[1])}`;
      const evidence = rule.map((unit, i) => `${gameTime(times[i])} ${structureName(unit)}`).join(" · ");
      patterns.push({ pid, label, evidence });
      break;
    }
  }
  return patterns;
}

function structureName(unit) {
  return unit.replace(/([a-z])([A-Z])/g, "$1 $2");
}

function validTeamRoster(players) {
  return Array.isArray(players) && players.length === 6
    && players.every(p => Number.isInteger(p?.pid) && p.pid > 0 && Number.isInteger(p.team) && p.team > 0)
    && new Set(players.map(p => p.pid)).size === 6 && new Set(players.map(p => p.team)).size === 2
    && players.filter(p => p.team === players[0].team).length === 3;
}

export function teamTiming(starts, players) {
  if (!validTeamRoster(players) || !Array.isArray(starts)) return [];
  const production = { Terran: "Barracks", Protoss: "Gateway", Zerg: "SpawningPool" };
  const expansion = { Terran: "CommandCenter", Protoss: "Nexus", Zerg: "Hatchery" };
  const sides = new Map();
  const groups = new Map();
  for (const row of starts) {
    const owner = players.find(p => p.pid === row?.pid);
    if (!owner || !Number.isInteger(row.second) || row.second <= 0 || row.second > 300
        || !["self", "ally", "opponent"].includes(row.side) || !row.unit) continue;
    const side = row.side === "opponent" ? "opponent" : "own";
    if (sides.has(side) && sides.get(side) !== owner.team) return [];
    sides.set(side, owner.team);
    if (sides.get("own") === sides.get("opponent")) return [];
    const kind = row.unit === production[owner.race] ? "production" : row.unit === expansion[owner.race] ? "expansion" : null;
    if (!kind) continue;
    const key = side + kind;
    if (!groups.has(key)) groups.set(key, { side, kind, builders: new Map() });
    const { builders } = groups.get(key);
    if (!builders.has(row.pid) || builders.get(row.pid).second > row.second) builders.set(row.pid, row);
  }
  const pairs = [];
  for (const { side, kind, builders } of groups.values()) {
    const rows = [...builders.values()].sort((a,b) => a.second - b.second || a.pid - b.pid);
    for (let i = 1; i < rows.length; i++) {
      const first = rows[i - 1], second = rows[i];
      const gap = second.second - first.second;
      if (gap > 30) continue;
      pairs.push({ side, kind, first, second, gap });
      break;
    }
  }
  return pairs.sort((a,b) => a.first.second - b.first.second);
}

export function teamOpeningReview(analysis, learning, anchor = learning?.one_priority_correction?.evidence_anchor) {
  const timeline = teamEconomyTimeline(analysis, learning);
  const players = analysis.players;
  if (!timeline?.rows.length || anchor?.status !== "calculated"
      || !Number.isInteger(anchor.start_second) || !Number.isInteger(anchor.end_second)
      || anchor.start_second < 0 || anchor.end_second <= anchor.start_second || anchor.end_second > 300
      || !validTeamRoster(players)) return null;
  const self = players.find(p => String(p.pid) === String(learning.selected_player_pid));
  if (!self) return null;
  const starts = [];
  for (const event of Array.isArray(analysis.build_events) ? analysis.build_events : []) {
    if (event?.phase !== "started" || !Number.isInteger(event.second) || event.second <= 0
        || event.second > anchor.end_second || typeof event.unit !== "string" || !event.unit.trim()) continue;
    const owner = players.find(p => p.pid === event.pid);
    if (!owner) continue;
    const side = owner === self ? "self" : owner.team === self.team ? "ally" : "opponent";
    starts.push({ pid: owner.pid, side, unit: event.unit, second: event.second });
  }
  starts.sort((a, b) => a.second - b.second);
  const from = Math.max(0, anchor.start_second - 30);
  const lossSecond = timeline.rows.find(row => row.deaths.length && row.second >= from
    && row.second <= anchor.end_second)?.second ?? null;
  const events = selectedAnalysis(analysis, self.pid).opening_worker_events;
  const worker = { Protoss: "Probe", Terran: "SCV", Zerg: "Drone" }[self.race];
  const production = (Array.isArray(events) ? events : []).filter(e => e?.owner_pid === self.pid
    && worker && e.unit_type === worker && ["train", "born"].includes(e.kind)
    && Number.isInteger(e.second) && e.second > 0 && e.second <= 300).sort((a,b) => a.second - b.second);
  const next = kind => lossSecond === null ? null : production.find(e => e.second > lossSecond && e.kind === kind)?.second ?? null;
  const trainSecond = next("train");
  const birthSecond = next("born");
  let recovery = null;
  let drill = null;
  let tradeoff = "";
  if (lossSecond !== null && Array.isArray(events) && worker) {
    const command = trainSecond !== null ? `Next recorded ${worker} command at ${gameTime(trainSecond)}.` : "No later worker command recorded through 5:00.";
    const birth = birthSecond !== null ? `Next ${worker} appeared at ${gameTime(birthSecond)}, ${birthSecond - lossSecond}s after the loss.` : "No later worker birth recorded through 5:00.";
    recovery = `Worker loss at ${gameTime(lossSecond)}. ${command} ${birth}`;
    if (anchor.signal_code === "WORKER_CONTINUITY_STALL") {
      const check = self.race === "Zerg" ? "larvae and planned Drone morphs" : "your worker queue";
      const builds = starts.filter(row => row.side === "self" && row.second >= lossSecond && row.second < (trainSecond ?? 301));
      const example = builds.find(row => row.second >= anchor.start_second);
      if (example) {
        tradeoff = `You started ${structureName(example.unit)} at ${gameTime(example.second)}. Was that spending part of your team plan?`;
      }
      drill = `At ${gameTime(anchor.start_second)}, check ${check} and free supply. ${example ? `Decide whether the next ${worker} or ${structureName(example.unit)} takes priority. ` : ""}At ${gameTime(anchor.end_second)}, compare your worker count and explain any pause.`;
    }
  }
  return { lossSecond, trainSecond, birthSecond, starts, production, recovery, drill, tradeoff };
}

function teamBuildMarkup(review, players, app) {
  if (!review?.starts.length) return "";
  const patterns = openingPatterns(review.starts, players);
  const pairs = teamTiming(review.starts, players);
  const describe = event => {
    const owner = players.find(p => p.pid === event.pid);
    return `${gameTime(event.second)} · ${owner.name || owner.race} started ${structureName(event.unit)}`;
  };
  const timing = pairs.map(pair => `<div class="evidence-row"><div>
    <strong>${pair.side === "own" ? "Your team" : "Opponents"} · ${pair.kind === "production" ? "Production starts" : "Base starts"} · ${pair.gap ? pair.gap + "s apart" : "same second"}</strong>
    <small>${app.safe(describe(pair.first))}</small><small>${app.safe(describe(pair.second))}</small>
    </div></div>`).join("");
  const rows = players.map(player => {
    const starts = review.starts.filter(row => row.pid === player.pid);
    if (!starts.length) return "";
    const side = {self: "You", ally: "Ally", opponent: "Opponent"}[starts[0].side];
    const units = new Map();
    for (const row of starts) {
      const entry = units.get(row.unit) || { first: row.second, count: 0 };
      entry.count++;
      units.set(row.unit, entry);
    }
    const summary = [...units].map(([unit, entry]) =>
      `${gameTime(entry.first)} ${structureName(unit)}${entry.count > 1 ? ` ×${entry.count}` : ""}`).join(" · ");
    const pattern = patterns.find(entry => entry.pid === player.pid);
    return `<div class="evidence-row"><div><strong>${side} · ${app.safe(player.name || player.race)}</strong>
      ${pattern ? `<span>${app.safe(pattern.label)}</span><small>${app.safe(pattern.evidence)}</small>` : ""}
      <small>${app.safe(summary)}</small></div></div>`;
  });
  const expansions = review.starts.filter(row => ["Nexus", "Hatchery", "CommandCenter"].includes(row.unit));
  const expansion = own => expansions.find(row => (row.side !== "opponent") === own);
  const time = row => row ? gameTime(row.second) : "no recorded start";
  return `<details class="replay-disclosure"><summary>Compare both teams’ construction</summary>
    <div class="replay-disclosure-body">
    ${expansions.length ? `<p>First new base start · Your team ${time(expansion(true))} · Other team ${time(expansion(false))}</p>` : ""}
    ${timing ? `<h3>Close timings</h3><p>These teammates started similar structures within 30 seconds of each other. Timing alone cannot establish coordination.</p><div class="list-stack">${timing}</div>` : ""}
    <h3>Opening patterns</h3>
    <p>First recorded start and total starts per structure through the end of the window. These are observer facts. Scouting, completion and intent are unknown.</p>
    <div class="list-stack">${rows.join("")}</div></div></details>`;
}

function coordinationMarkup(analysis, review, time, app) {
  if (!review) return "";
  if (review.status !== "calculated") return `<p class="evidence-note">Team coordination unavailable. ${app.safe(review.reason)}</p>`;
  const name = pid => app.safe(analysis.players.find(p => String(p.pid) === String(pid))?.name || `Player ${pid}`);
  const rows = review.windows.map((w, index) => {
    const split = w.parallel_kills + w.parallel_losses > 0;
    const title = w.isolation_candidate ? "Possible isolation" : w.ally_kills ? "Nearby allied kills"
      : w.ally_losses ? "Nearby allied losses" : "Support unclear";
    const cue = w.isolation_candidate
      ? split ? "Check the other fight before committing. Could you have held back or called for a regroup?"
        : "Check ally positions before first contact. Could you have waited for support?"
      : w.ally_kills ? "Review whether you focused the same targets and when each player pulled back."
      : w.ally_losses ? "Review whether you could cover your ally’s retreat or disengage together."
      : "Check vision and ally positions before judging the engagement.";
    const r = w.reinforcement;
    return `<details class="replay-disclosure" ${index === 0 ? "open" : ""}>
      <summary><span><strong>${time(w.start_second)} · ${title}</strong>
        <small>Your kills · ${w.personal_kills} &nbsp; Your losses · ${w.personal_losses}${split ? " · Fighting elsewhere" : ""}</small></span></summary>
      <div class="replay-disclosure-body">
        <div><strong>Review through ${time(w.end_second)}</strong><p>${cue}</p></div>
        <div><strong>Ally support</strong><p>${w.ally_pids.length
          ? `${w.ally_pids.map(name).join(", ")} · Nearby kills credited to allies: ${w.ally_kills}. Allied losses: ${w.ally_losses}.`
          : "No nearby allied kills or losses recorded. Allies may still have helped."}
          ${Number.isFinite(w.first_ally_second) ? `First nearby allied kill at ${time(w.first_ally_second)}.` : ""}</p></div>
        <div><strong>Simultaneous attacks</strong><p>${split
          ? `${w.parallel_pids.map(name).join(", ")} · Allied kills elsewhere: ${w.parallel_kills}. Allied losses elsewhere: ${w.parallel_losses}. Check whether splitting up was part of the plan.`
          : "No separate allied exchange recorded in this interval."}</p></div>
        <div><strong>Reinforcement timing</strong><p>${r
          ? `${name(r.pid)} · ${app.safe(r.unit_type)} produced at ${time(r.born_second)}, credited with a nearby kill at ${time(r.second)}. That’s ${r.second - r.born_second} tracker second${r.second - r.born_second === 1 ? "" : "s"} from production to the recorded kill.`
          : "No newly produced unit could be linked to a nearby follow-up kill. Check the rally path in the replay."}</p></div>
      </div></details>`;
  });
  return `<section aria-labelledby="coordinationTitle"><h3 id="coordinationTitle">Team coordination</h3>
    <p class="evidence-note">Ranked by your kills and losses in up to 20 tracker seconds. Nearby means within 25 map units of the first casualty. Elsewhere means over 50. Casualty locations cannot prove unit arrival, intent or lack of support.</p>
    ${rows.join("")}
    <p class="evidence-note">Reinforcement checks match the same unit from production during or after the exchange to a nearby kill in the next 60 tracker seconds. Older reports may need re-import for unit IDs.</p></section>`;
}

const scoreKey = "master-intel.team-objectives.v1";

export function mountScorecard(root, app, learning, caseId, onHistory) {
  const host = root.querySelector("[data-objective]");
  if (!host) return;
  const current = learning.team_objective;
  const context = learning.team_score_context;
  const prior = learning.team_trends?.at(-2);
  if (!context || !caseId) {
    host.insertAdjacentHTML("beforeend", '<p class="evidence-note">Tracking requires a comparable 3v3 with a confirmed player and complete opening data.</p>');
    return;
  }
  const {player, digest, played_at, signals} = context;
  const read = () => {
    const rows = JSON.parse(localStorage.getItem(scoreKey) || "[]");
    if (!Array.isArray(rows)) throw new Error();
    return rows;
  };
  const matches = row => row.player === player && row.digest === digest;
  function draw() {
    const rows = read();

    const saved = rows.find(matches);
    const previous = prior && rows.find(row => row.player === player && row.caseId === prior.case_id
      && row.digest !== digest && Date.parse(row.played_at) === Date.parse(prior.played_at)
      && Date.parse(row.played_at) < Date.parse(played_at));
    const goal = previous?.objective;
    const answer = previous?.results?.[digest];
    let objective = saved?.objective || current;
    let card = "";
    if (goal) {
      const latestGame = learning.team_trends.at(-1);
      const signal = goal.domain === "economy" ? signals[goal.code] : null;
      const teamwork = goal.domain === "teamwork" ? latestGame.teamwork : null;
      const evidence = signal === true ? "The opening cue repeated."
        : signal === false ? "The opening cue was absent."
        : Number.isFinite(teamwork?.[goal.code]) ? "The teamwork cue repeated."
        : teamwork && latestGame.teamwork_eligible?.includes(goal.code) ? "The teamwork cue was absent."
        : "The replay cannot confirm this action.";
      const status = answer === "yes" ? "Completed" : answer === "no" ? "Missed" : answer === "unsure" ? "Unsure" : "Unconfirmed";
      if (!saved && !answer && (signal === true || Number.isFinite(teamwork?.[goal.code]))) {
        objective = {...goal, reason: "The cue repeated. Keep this check until you confirm how the attempt went."};
      } else if (!saved && answer === "no") {
        objective = {...goal, reason: "You reported missing this check. Repeat it once before switching focus."};
      } else if (!saved && answer === "yes") {
        const same = current.domain === goal.domain && current.code === goal.code;
        objective = {...current, reason: (same ? "You met the check. Reinforce it once more. " :
          "You met the previous check. ") + current.reason};
      }
      card = `<section aria-label="Improvement scorecard">
        <span class="eyebrow">Previous objective · ${status}</span>
        <h3>${app.safe(goal.title)}</h3>
        <p>${app.safe(goal.action)}</p>
        <p>${app.safe(goal.measure)}</p>
        <p class="evidence-note">Replay evidence · ${evidence}</p>
        <p>Player report · ${status}</p>
        ${saved ? "" : '<div class="button-row"><button class="button secondary" data-score="yes">Completed</button><button class="button secondary" data-score="no">Missed</button><button class="button secondary" data-score="unsure">Unsure</button></div>'}
        <a href="#/replay/${encodeURIComponent(previous.caseId)}">Review previous game</a>
      </section>`;
    }
    const report = summarizeProgress(learning.team_score_games || [], rows, player);
    const week = weeklyPlan(report.entries, saved ? current : objective);
    const target = week.next || week.focus;
    if (!saved && (target.code !== objective.code || target.domain !== objective.domain)) {
      const reason = week.stage === "advance" ? "You met this week’s goal. Try the next priority."
        : week.stage === "start" ? "This priority comes from your previous reports and current replay."
        : "Keep this week’s focus until you complete two consecutive checks.";
      objective = {...target, reason};
    }
    onHistory?.(report, week, saved?.objective);
    host.innerHTML = card + objectiveMarkup(objective, app) +
      (saved ? '<p role="status">Tracking for the next comparable game on this device.</p>'
        : '<button class="button secondary" data-track>Track this objective</button><p class="evidence-note">Save this check locally for the next matching replay. Tracking locks this game’s report.</p>');
    host.onclick = event => {
      const button = event.target.closest("button");
      if (!button) return;
      try {
        const latest = read();
        if (JSON.stringify(latest) !== JSON.stringify(rows)) return draw();
        if (button.hasAttribute("data-track") && !saved) {
          rows.push({caseId, digest, player, played_at, objective, results: {}});
        } else if (button.dataset.score && previous && !saved) {
          previous.results[digest] = button.dataset.score;
        } else return;
        localStorage.setItem(scoreKey, JSON.stringify(rows.slice(-100)));
        draw();
        host.focus();
      } catch {
        host.insertAdjacentHTML("beforeend", '<p role="alert">Could not save this scorecard locally.</p>');
      }
    };
  }
  try { draw(); } catch {
    host.insertAdjacentHTML("beforeend", '<p role="alert">Local scorecard unavailable.</p>');
  }
}
export function objectiveMarkup(objective, app) {
  const labels = {economy: "Economy", composition: "Army composition", engagement: "Engagement", teamwork: "Teamwork", baseline: "Baseline"};
  return `<span class="eyebrow">Next game objective · ${labels[objective.domain]}</span>
    <h2>${app.safe(objective.title)}</h2>
    <p>${app.safe(objective.action)}</p>
    <p><strong>Success check</strong> · ${app.safe(objective.measure)}</p>
    <p class="evidence-note"><strong>Why this objective</strong> · ${app.safe(objective.reason)}</p>`;
}

function postgameMarkup(analysis, learning, app) {
  const loss = learning?.loss_review;
  const coordination = learning?.team_coordination;
  const report = loss?.status === "calculated" ? loss : learning?.postgame_review;
  if (!report && !coordination) return "";
  const confirmed = report?.outcome === "loss";
  const duration = analysis.replay?.duration_seconds;
  const tracker = report?.tracker_duration || coordination?.tracker_duration;
  const scale = duration > 0 && tracker > 0 ? duration / tracker : 1;
  const time = second => scale === 1 ? gameTime(second)
    : `≈${gameTime(Math.round(second * scale))} (${gameTime(second)} tracker)`;
  const teamReview = coordinationMarkup(analysis, coordination, time, app);
  if (!report) return `<section class="panel" id="teamPostgame" aria-labelledby="postgameTitle">
    <h2 id="postgameTitle" tabindex="-1">3v3 postgame review</h2>${teamReview}</section>`;
  const units = counts => Object.entries(counts).map(([name, n]) => `${Number(n)} × ${app.safe(name)}`).join(", ") || "none recorded";
  const reading = sample => {
    if (!sample) return "No nearby reading";
    const values = [["workers", "workers"], ["minerals", "minerals"], ["gas", "gas"]]
      .filter(([key]) => Number.isFinite(sample[key])).map(([key, label]) => `${sample[key].toLocaleString("en-US")} ${label}`);
    if (Number.isFinite(sample.army_minerals) && Number.isFinite(sample.army_vespene)) {
      values.push(`${(sample.army_minerals + sample.army_vespene).toLocaleString("en-US")} in army resources`);
    }
    return `${time(sample.second)} · ${values.join(" · ") || "No resource readings"}`;
  };
  const windows = report.windows.map((w, index) => {
    const losses = [w.workers_lost ? `${w.workers_lost} worker${w.workers_lost === 1 ? "" : "s"}` : "", Object.keys(w.army_lost).length ? units(w.army_lost) : ""].filter(Boolean);
    return `<details class="replay-disclosure" ${index ? "" : "open"}>
      <summary><span><strong>${time(w.start_second)} · ${w.total_lost} losses</strong>
        <small>${losses.join(", ")}</small></span></summary>
      <div class="replay-disclosure-body">
        <p>Last loss at ${time(w.end_second)}. ${w.opponent_count} opposing player${w.opponent_count === 1 ? "" : "s"} credited.
          ${w.spread_out ? "Losses were spread out and may represent separate fights." : ""}</p>
        <p><strong>Before</strong> · ${reading(w.before)}</p>
        <p>Army production in the prior ${Math.min(w.start_second, 60)} tracker seconds · ${units(w.army_births_before)}</p>
        ${w.recovery_end > w.end_second ? `<p><strong>Recovery through ${time(w.recovery_end)}</strong><br>Workers produced · ${w.worker_births}<br>Army production · ${units(w.reinforcements)}</p>
        <p><strong>After</strong> · ${reading(w.after)}</p>` : "<p>The replay ends before recovery can be observed.</p>"}
      </div></details>`;
  });
  return `<section class="panel" id="teamPostgame" aria-labelledby="postgameTitle">
    <header class="panel-head"><div><span class="eyebrow">3v3 · ${confirmed ? "Defeat" : "Result unknown"}</span>
      <h2 id="postgameTitle" tabindex="-1">${confirmed ? "Loss review" : "Postgame review"}</h2>
      <p>${confirmed ? "Review these moments before changing your plan." : "The replay does not identify a winner."}</p>
    </div></header>
    ${report.priorities.length ? `<h3>What to review first</h3><ol>${report.priorities.map(p =>
      `<li><strong>${app.safe(p.title)} · ${time(p.second)}</strong><p>${app.safe(p.action)}</p></li>`).join("")}</ol>` : ""}
    ${teamReview}
    <h3>Army composition across the match</h3>
    <p>Tracked births · ${units(report.army_born)}<br>Lost to opponents · ${units(report.army_lost)}</p>
    <p class="evidence-note">Births can include units ordered earlier. Morphs and unsupported units may be missing. These records cannot establish which units fought together.</p>
    <h3>Engagements to inspect</h3>
    <p class="evidence-note">Up to three windows ranked by your unit losses to opponents within 20 tracker seconds, earliest first on ties. Counts include workers and do not measure trade value or explain the outcome. ${scale === 1 ? "Times use the tracker clock." : "Approximate match times use the ratio of match to tracker duration."}</p>
    ${windows.join("") || "<p>No window had two or more qualifying losses.</p>"}
  </section>`;
}

function teamHistoryMarkup(learning) {
  const rows = learning.team_history || [];
  const criteria = "Select yourself in each replay. Comparisons require the same player name, race, map, patch and race mix on each side.";
  if (!rows.length) return `<p class="evidence-note">No reliable 3v3 comparison yet. ${criteria}</p>`;
  return `<h3>Your 3v3 openings through 5:00</h3>
    <div class="timeline">${rows.map(({code, games, cohort_games, current, previous, recurring}) => {
      const change = current
        ? previous ? "Seen in both games" : "Returned or new this game"
        : previous ? "Absent this game" : "Absent in both games";
      const priority = code === learning.one_priority_correction?.code ? "Opening focus · " : "";
      return `<div class="timeline-row"><strong>${Number(games)}/${Number(cohort_games)}</strong>
        <div><strong>${teamSignals[code][0]}</strong><br>
        <small>${priority}${change}${recurring && current && !priority ? " · Recurring" : ""}</small></div></div>`;
    }).join("")}</div>
    <p class="evidence-note">Counts include this game and earlier measurable games. Changes compare the last two measurable games. A single change cannot establish improvement. ${criteria}</p>`;
}

function teamEconomyMarkup(analysis, learning, app) {
  const timeline = teamEconomyTimeline(analysis, learning);
  if (!timeline?.rows.length) return "";
  const anchor = learning.one_priority_correction?.evidence_anchor;
  const start = anchor?.status === "calculated" ? Math.max(0, anchor.start_second - 30) : 0;
  const end = Math.min(300, anchor?.end_second ?? 300);
  const review = teamOpeningReview(analysis, learning);
  const until = Math.max(end, review?.birthSecond ?? 0, review?.trainSecond ?? 0);
  const moments = new Map(timeline.rows.map(row => [row.second, row]));
  function at(second) {
    if (!moments.has(second)) moments.set(second, {second, deaths: []});
    return moments.get(second);
  }
  for (const build of review?.starts || []) {
    if (build.side === "self") (at(build.second).builds ??= []).push(structureName(build.unit));
  }
  for (const event of review?.production || []) (at(event.second).events ??= []).push(event);
  const rows = [...moments.values()].filter(row => row.second >= start && row.second <= until)
    .sort((a,b) => a.second - b.second);
  const loss = rows.find(row => row.deaths.length);
  const known = n => Number.isFinite(n) && n >= 0;
  const count = n => known(n) ? n.toLocaleString("en-US") : "—";
  return `<h3>Your economy · ${gameTime(start)}–${gameTime(until)}</h3>
    ${review?.recovery ? `<p>${app.safe(review.recovery)}</p><p class="evidence-note">A command may be canceled. A birth may come from an earlier order. Queue idle time is unknown.</p>`
      : loss ? `<p>Review the worker loss at ${gameTime(loss.second)}. Compare supply and minerals before and after it.</p>` : ""}
    ${review?.tradeoff ? `<p>${app.safe(review.tradeoff)}</p>` : ""}
    ${review && learning.worker_scenario?.summary ? `<p><strong>One extra worker · hypothetical</strong><br>${app.safe(learning.worker_scenario.summary)}</p>` : ""}
    ${review && learning.worker_scenario?.timing_comparison?.summary ? `<p><strong>Reserve now or wait?</strong><br>${app.safe(learning.worker_scenario.timing_comparison.summary)}</p>` : ""}
    ${teamBuildMarkup(review, analysis.players, app)}
    <p class="evidence-note">${timeline.deathsAvailable
      ? "Worker deaths are tracker events. A count change alone cannot explain a loss."
      : "This report has no individual worker death records. A lower worker count alone cannot confirm a loss."}
      Supply shows used / capacity. A dash means the reading is missing.</p>
    <div class="timeline team-economy">${rows.map(({second, sample, deaths, events = [], builds = []}) => {
      const death = deaths.length ? `<div><strong>${deaths.length} worker ${deaths.length === 1 ? "death" : "deaths"} · ${deaths.join(", ")}</strong></div>` : "";
      const supply = sample && known(sample.food_used) && known(sample.food_made)
        ? `${count(sample.food_used)}/${count(sample.food_made)} supply${sample.food_used >= sample.food_made && sample.food_made > 0 ? " (full)" : ""}` : "— supply";
      const stats = sample ? `<small>${count(sample.workers)} workers · ${supply} · ${count(sample.minerals)} minerals</small>` : "";
      const orders = events.map(e => `<div>${app.safe(e.unit_type)} ${e.kind === "born" ? "appeared" : "training command"}</div>`).join("");
      const construction = builds.map(unit => `<div>Started ${app.safe(unit)}</div>`).join("");
      return `<div class="timeline-row"><time>${gameTime(second)}</time><div>${death}${orders}${construction}${stats}</div></div>`;
    }).join("")}</div>`;
}

function replayAutopsyMarkup(analysis, learning, drill, app, statSamples) {
  const model = replayAutopsyModel(analysis, learning);
  const team = Boolean(learning?.team_matchup);
  const objective = learning?.team_objective;
  const hasWindow = model.startSecond !== null;
  const startPercent = hasWindow ? model.startSecond / 3 : 0;
  const widthPercent = hasWindow ? (model.endSecond - model.startSecond) / 3 : 0;
  return `<section class="replay-autopsy" aria-labelledby="autopsyTitle" data-capture-second="${team ? "" : model.startSecond ?? ""}">
    <h2 class="sr-only" id="autopsyTitle" tabindex="-1">Replay comparison and practice target</h2>
    <div class="autopsy-layout">
      <figure class="autopsy-comparison">
      <div class="autopsy-theater" style="--split:50%">
        <div class="autopsy-frame autopsy-frame-truth"><img data-autopsy-truth src="${AUTOPSY_ASSETS.truth}" alt="Tactical reconstruction showing information outside the player's visible view"></div>
        <div class="autopsy-frame autopsy-frame-player"><img data-autopsy-player src="${AUTOPSY_ASSETS.player}" alt="Tactical reconstruction of the player's economy-focused view"></div>
        <div class="autopsy-view-label autopsy-view-player"><strong>Your view</strong><span data-player-label>Tactical reconstruction</span></div>
        <div class="autopsy-view-label autopsy-view-truth"><strong>Observer view</strong><span data-truth-label>Tactical reconstruction</span></div>
        <div class="autopsy-divider" aria-hidden="true"><span>‹ ›</span></div>
        <label class="autopsy-scrubber"><span class="sr-only">Compare your view with the observer view</span><input id="autopsyCompare" type="range" min="0" max="100" value="50" aria-valuetext="50% player view" aria-describedby="autopsyCompareHint"></label>
      </div>
      <figcaption class="autopsy-caption">
        <div class="autopsy-caption-top">
          <strong class="autopsy-time">${app.safe(model.windowLabel)}</strong>
          <span id="autopsyCompareHint">Drag to compare. Arrow keys also work.</span>
          <div class="autopsy-readiness" id="autopsyReadiness" role="status"><strong>Reconstruction ready now</strong><span>${team ? "3v3 uses your replay stats with illustrative images." : model.observed && hasWindow ? "Checking local SC2 frame renderer…" : "Actual frame capture requires an observed replay with a supported timestamp."}</span></div>
        </div>
        ${statSamples ? '<button class="button secondary autopsy-stats-toggle" id="autopsyStatsToggle" aria-expanded="false" aria-controls="autopsyStatsPanel">Show replay stats</button>' : ""}
        ${statSamples ? replayStatsMarkup(statSamples, model.startSecond) : ""}
        <details class="autopsy-frame-source"><summary>Frame source</summary><p class="autopsy-reconstruction">${team ? "These illustrations do not show the players’ actual positions or vision." : "Illustrative reconstruction until the local SC2 renderer returns actual replay frames"}</p></details>
      </figcaption>
      </figure>
      <aside class="autopsy-verdict">
        ${objective ? `<div data-objective tabindex="-1">${objectiveMarkup(objective, app)}</div>` : ""}
        ${objective ? "<details><summary>Opening analysis and optional drill</summary>" : ""}
        <span class="eyebrow">${objective ? "Opening evidence" : drill ? "Next practice target" : "Replay finding"}</span>
        <h2>${app.safe(model.title)}</h2>
        ${team && model.hasRecurrence ? `<p class="evidence-note">${app.safe(model.recurrence)}</p>` : ""}
        <p>${app.safe(team && drill && drill.target !== learning.one_priority_correction?.target ? drill.target : model.action)}</p>
        ${hasWindow ? `<p class="evidence-note"><strong>${app.safe(model.windowLabel)}</strong> · ${app.safe(model.signal)}</p>` : ""}
        ${drill ? '<button class="button primary" id="autopsyDrill">Use this practice target</button>' : ""}
        ${objective ? "</details>" : ""}
        ${learning?.loss_review?.status === "calculated" || learning?.postgame_review?.status === "calculated" || learning?.team_coordination?.status === "calculated"
          ? '<button class="button secondary" id="autopsyPostgame" aria-controls="teamPostgame">See postgame report</button>' : ""}
        <button class="button secondary" id="autopsyReview" aria-controls="autopsyChain">See event timeline</button>
        <details class="autopsy-legend"><summary>How to read the evidence</summary>
          <div class="observed"><strong>Observed fact</strong><small>Recorded replay metadata or parser fact</small></div>
          <div class="derived"><strong>Derived timing</strong><small>Calculated from replay-local facts</small></div>
          <div class="withheld"><strong>Withheld intent</strong><small>Requires a player report</small></div>
        </details>
      </aside>
    </div>
    <details class="autopsy-chain" id="autopsyChain"><summary>Event timeline</summary>
      ${hasWindow ? `<div class="autopsy-evidence-window">
        <strong>${app.safe(model.windowLabel)}</strong>
        <p>${app.safe(model.signal)}</p>
        <div class="autopsy-evidence-track" aria-hidden="true">
          <span style="--window-start:${startPercent}%;--window-width:${widthPercent}%"></span>
        </div>
        <div class="autopsy-evidence-axis" aria-hidden="true"><span>0:00</span><span>5:00</span></div>
      </div>` : '<p>No supported evidence window for this recommendation.</p>'}
      ${team ? teamHistoryMarkup(learning) : `<p>${app.safe(model.recurrence)}</p>`}
      ${team && statSamples ? teamEconomyMarkup(analysis, learning, app) : ""}
      ${model.practiceFit ? `<p>${app.safe(model.practiceFit)}</p>` : ""}
      <p class="evidence-note"><strong>Requires your report:</strong> ${app.safe(model.unknown)}</p>
      <p class="evidence-note">Intent withheld. Causal claim withheld.</p>
    </details>
  </section>`;
}

async function hydrateAutopsyFrames(root, app, caseId, playerPid, second, observed, parser) {
  const readiness = root.querySelector("#autopsyReadiness");
  if (!readiness || !observed) return;
  try {
    const renderer = await app.api.captureStatus();
    if (!root.contains(readiness)) return;
    if (!renderer.available) {
      readiness.innerHTML = `<strong>Reconstruction ready now</strong><span>${app.safe(renderer.reason || "Local SC2 frame rendering is unavailable.")}</span>`;
      return;
    }
    readiness.innerHTML = "<strong>Reconstruction ready now</strong><span>Rendering one actual replay moment in the background…</span>";
    // sc2reader event seconds used by the review anchor advance every 16 loops.
    const trackerLoop = parser === "sc2reader" ? Number(second) * 16 : null;
    const capture = await app.api.captureReplayMoment({
      case_id: caseId,
      player_id: Number(playerPid),
      second: Number(second),
      ...(trackerLoop === null ? {} : { game_loop: trackerLoop }),
      moment_key: `autopsy-${Math.round(Number(second))}`,
    });
    if (!root.contains(readiness)) return;
    const playerUrl = capture.frames?.player?.url;
    const truthUrl = capture.frames?.truth?.url;
    if (!playerUrl || !truthUrl) throw new Error("The renderer returned no usable replay frames.");
    await Promise.all([playerUrl, truthUrl].map((url) => new Promise((resolve, reject) => {
      const image = new Image();
      image.onload = resolve;
      image.onerror = reject;
      image.src = url;
    })));
    if (!root.contains(readiness)) return;
    const playerFrame = root.querySelector("[data-autopsy-player]");
    const observerFrame = root.querySelector("[data-autopsy-truth]");
    playerFrame.src = playerUrl;
    playerFrame.alt = "Replay frame with player visibility";
    observerFrame.src = truthUrl;
    observerFrame.alt = "Replay frame with observer visibility";
    root.querySelector("[data-player-label]").textContent = capture.camera?.source === "recorded replay camera" ? "Actual replay frame · recorded camera" : "Actual replay frame · renderer camera";
    root.querySelector("[data-truth-label]").textContent = "Actual replay frame · fog disabled";
    root.querySelector(".autopsy-reconstruction").textContent = capture.evidence_boundary || "Actual frames rendered locally from this replay.";
    readiness.innerHTML = "<strong>Actual replay frames ready</strong><span>Loaded from the local SC2 renderer and cached for this moment.</span>";
  } catch (error) {
    if (!root.contains(readiness)) return;
    readiness.innerHTML = `<strong>Reconstruction remains available</strong><span>${app.safe(error.message || error)} Actual replay evidence is still available below.</span>`;
  }
}

function coachRead(analysis, caseId, playerPid, learning, app, { showActivation = true } = {}) {
  const player = (analysis.players || []).find((row) => String(row.pid) === String(playerPid));
  if (!playerPid) return `<section class="panel coach-read is-withheld"><header class="panel-head"><div><span class="eyebrow">Coach read</span><h2>Personal coaching is withheld.</h2><p>Choose which replay player is you. The app will not silently turn the first player record into personal advice.</p></div><span class="badge warn">Selection required</span></header></section>`;
  const correction = learning?.one_priority_correction || {};
  const presentation = CORRECTION_PRESENTATION[correction.code] || {};
  const title = correction.title || presentation.title;
  const measure = correction.measure || presentation.measure;
  const signal = correction.evidence_anchor || {};
  const measurement = correction.measurement || {};
  const evidenceClass = analysis?.source?.evidence_class || learning?.source_evidence_class || "unknown";
  const synthetic = String(evidenceClass).startsWith("synthetic");
  const when = signal.status === "calculated" ? gameTime(signal.start_second) : "Baseline not established";
  if (synthetic) return `<section class="panel coach-read is-withheld"><header class="panel-head"><div><span class="eyebrow">Synthetic tutorial · ${app.safe(player?.name || `Player ${playerPid}`)}</span><h2>${app.safe(title || "Practice-target preview")}</h2><p>This generated fixture can demonstrate the evidence contract, but it cannot create replay-derived personal coaching or a Guided Execution drill.</p></div><span class="badge warn">Tutorial only</span></header>${title ? `<div class="coach-read-grid"><div><span>Fixture signal</span><strong>${app.safe(when)}</strong></div><div><span>A real replay could observe</span><strong>${app.safe(measurement.replay_observed_component || "A parser-supported signal")}</strong></div><div><span>Only a player can report</span><strong>${app.safe(measurement.player_report_component || "Whether the behavior was deliberate and what caused it")}</strong></div><div><span>Follow-up rule</span><strong>${app.safe(measure || "Review a comparable real replay manually.")}</strong></div></div>` : ""}<div class="button-row"><button class="button primary" id="syntheticImportReplay">Import a real replay</button><a class="button secondary" href="#/practice?replay=${encodeURIComponent(caseId)}">Open baseline practice</a></div><p class="evidence-note">Synthetic data remains tutorial context. Personal correction, outcome, and improvement claims are withheld.</p></section>`;
  if (evidenceClass !== "observed_replay") return `<section class="panel coach-read is-withheld"><header class="panel-head"><div><span class="eyebrow">Evidence authority unresolved · ${app.safe(player?.name || `Player ${playerPid}`)}</span><h2>Personal coaching is withheld.</h2><p>This case does not declare observed-replay authority, so it cannot create a replay-derived correction or Guided Execution drill.</p></div><span class="badge warn">Unknown source</span></header><div class="button-row"><button class="button primary" id="syntheticImportReplay">Import a real replay</button><a class="button secondary" href="#/practice?replay=${encodeURIComponent(caseId)}">Open baseline practice</a></div></section>`;
  if (!title || correction.status === "withheld") return `<section class="panel coach-read is-withheld"><header class="panel-head"><div><span class="eyebrow">Your next practice target · ${app.safe(player?.name || `Player ${playerPid}`)}</span><h2>No supported execution correction yet.</h2><p>${app.safe(correction.reason || learning?.reason || "The selected player's normalized facts do not support a bounded correction.")}</p></div><span class="badge warn">Withheld</span></header><a class="button secondary" href="#/practice?replay=${encodeURIComponent(caseId)}">Collect a baseline instead</a></section>`;
  if (signal.status !== "calculated") return `<section class="panel coach-read is-withheld"><header class="panel-head"><div><span class="eyebrow">Your next practice target · ${app.safe(player?.name || `Player ${playerPid}`)}</span><h2>Correction-specific baseline not established.</h2><p>The selected five-minute correction has no qualifying matching signal before 5:00, so it cannot become a replay-derived execution drill.</p></div><span class="badge warn">Withheld</span></header><a class="button secondary" href="#/practice?replay=${encodeURIComponent(caseId)}">Collect a baseline instead</a></section>`;
  return `<section class="panel coach-read"><header class="panel-head"><div><span class="eyebrow">Your next practice target · ${app.safe(player?.name || `Player ${playerPid}`)}</span><h2>${app.safe(title)}</h2><p>${app.safe(correction.action)}</p></div><span class="badge ${signal.status === "calculated" ? "good" : "warn"}">${signal.status === "calculated" ? "Evidence-timed" : "Baseline needed"}</span></header><div class="coach-read-grid"><div><span>Correction-specific signal</span><strong>${app.safe(when)}</strong></div><div><span>Replay can observe</span><strong>${app.safe(measurement.replay_observed_component || "The relevant replay signal when parser facts are available")}</strong></div><div><span>Only you can report</span><strong>${app.safe(measurement.player_report_component || "Whether the behavior was deliberate and what caused it")}</strong></div><div><span>Follow-up rule</span><strong>${app.safe(measure || "Review the same target in a later comparable replay.")}</strong></div></div><div class="button-row">${showActivation ? '<button class="button primary" id="activateCorrection">Use this practice target</button>' : ""}<a class="button secondary" href="#/practice?replay=${encodeURIComponent(caseId)}">Review all practice options</a></div><p class="evidence-note">Derived practice hypothesis · player report now · manual next-replay review later. Automatic improvement verification is not implemented.</p></section>`;
}

export async function render({ root, route, app, lesson = null }) {
  const token = app.state.routeToken;
  await app.refreshSummary();
  if (token !== app.state.routeToken) return;
  const caseId = route.params[0];
  let selectedPid = app.getReplayPlayer(caseId);
  let manifest = null;
  let analysis = null;
  let learning = null;
  let caseError = null;
  let sessionFallback = false;
  let selectionRecoveryRequired = false;
  let selectionAuthority = null;
  try {
    const result = await app.api.caseDetail(caseId, selectedPid);
    if (token !== app.state.routeToken) return;
    manifest = result.manifest;
    analysis = result.analysis;
    learning = result.learning;
    selectedPid = result.selected_player_pid || null;
    selectionRecoveryRequired = Boolean(result.selection_recovery_required);
    selectionAuthority = selectionRecoveryRequired ? null : result.selection_authority;
    if (analysis.players?.length === 6) app.rememberReplayPlayer(caseId, selectedPid);
  } catch (error) {
    caseError = error;
    const stored = app.getStoredReplay();
    if (stored?.case?.id === caseId) {
      sessionFallback = true;
      analysis = stored;
      manifest = {
        case_id: caseId,
        display_name: stored.case.display_name,
        map: stored.replay?.map,
        duration: stored.replay?.duration,
        players: stored.players,
      };
    }
  }

  if (!analysis || !manifest) {
    const unavailable = caseError && caseError.status !== 404;
    root.innerHTML = `<section class="route-head"><div><span class="eyebrow">Replay analysis</span><h1>${unavailable ? "Replay report is temporarily unavailable." : "Replay report not found."}</h1><p>${unavailable ? "The local case could not be read. It was not deleted, and no learning conclusion was generated." : "The local case may have been deleted or the identifier is invalid."}</p></div><div class="button-row">${unavailable ? '<button class="button primary" id="replayCaseRetry">Retry report</button>' : '<button class="button primary" id="replayImportMissing">Import replay</button>'}</div></section>`;
    root.querySelector("#replayImportMissing")?.addEventListener("click", app.chooseReplay);
    root.querySelector("#replayCaseRetry")?.addEventListener("click", () => render({ root, route, app }));
    return;
  }

  const replayMeta = analysis.replay || {};
  const players = analysis.players || manifest.players || [];
  if (!players.some((player) => String(player.pid) === String(selectedPid || ""))) selectedPid = null;
  const map = replayMeta.map || manifest.map || "Unknown map";
  const duration = replayMeta.duration || manifest.duration;
  const patch = replayPatch(analysis, manifest) || "Not reported";
  const playersKnown = app.state.loads.players.hasValue;
  const evidenceClass = analysis.source?.evidence_class || learning?.source_evidence_class || "unknown";
  const observed = evidenceClass === "observed_replay";
  const economy = observed && selectedPid && !sessionFallback ? selectedAnalysis(analysis, selectedPid).hard_data : null;
  const synthetic = String(evidenceClass).startsWith("synthetic");
  const authorityLabel = observed ? "Replay analysis" : synthetic ? "Synthetic tutorial analysis" : "Evidence authority unresolved";
  const selectedPlayer = players.find((player) => String(player.pid) === String(selectedPid));
  const activeDrill = app.getActiveDrill();
  const autopsyDrill = selectedPid && !sessionFallback ? correctionDrill(analysis, caseId, selectedPid, learning, manifest) : null;
  let origin = null;
  const lessonFocus = isLessonFocus(activeDrill);
  if ((lessonFocus || activeDrill?.sourceMatchup?.startsWith("3v3")) && activeDrill.sourceCaseId !== caseId && selectedPid && observed && !sessionFallback) {
    origin = await app.api.caseDetail(activeDrill.sourceCaseId).catch(() => null);
    if (token !== app.state.routeToken) return;
    if (origin) app.rememberReplayPlayer(activeDrill.sourceCaseId, origin.selected_player_pid);
  }
  const followup = replayFollowup(analysis, caseId, selectedPid, learning, activeDrill, manifest, origin, selectionAuthority);
  if (followup && activeDrill && ["met", "missed", "needs-report", "not-observed"].includes(followup.status)) {
    const targetPlayedAt = analysis.replay?.date || manifest?.played_at || null;
    const targetDigest = analysis.source?.digest_sha256 || selectedAnalysis(analysis, selectedPid).hard_data?.fact_envelope?.source?.digest_sha256 || manifest?.digest_sha256 || caseId;
    app.recordReplayFollowup({
      id: [activeDrill.sourceCaseId, caseId, activeDrill.focusCode, activeDrill.playerPid, selectedPid, activeDrill.createdAt].join(":"),
      teamComparisonVersion: activeDrill.sourceMatchup?.startsWith("3v3") ? 1 : null,
      sourceCaseId: String(activeDrill.sourceCaseId),
      targetCaseId: String(caseId),
      sourceDigest: activeDrill.sourceDigest || String(activeDrill.sourceCaseId),
      targetDigest: String(targetDigest),
      sourcePlayerPid: String(activeDrill.playerPid),
      targetPlayerPid: String(selectedPid),
      sourcePlayedAt: lessonFocus ? replayStamp(activeDrill.sourcePlayedAt) : activeDrill.sourcePlayedAt,
      targetPlayedAt: lessonFocus ? replayStamp(targetPlayedAt) : targetPlayedAt,
      drillCreatedAt: activeDrill.createdAt,
      focusCode: activeDrill.focusCode,
      criterion: activeDrill.successCriterion || activeDrill.measure,
      status: followup.status,
      title: followup.title,
      detail: followup.detail,
      recovery: followup.recovery || null,
    });
  }

  if (lesson && observed && selectedPid && !sessionFallback && !selectionRecoveryRequired) {
    lesson({root, app, caseId, analysis, learning, manifest, selectedPid, drill: autopsyDrill,
      focusCheck: lessonFocus ? followup : null});
    return;
  }
  root.innerHTML = `
    <section class="route-head compact replay-page-head">
      <div><span class="eyebrow">${observed ? "Replay Autopsy" : authorityLabel}</span><h1>${app.safe(manifest.display_name || manifest.source_filename || "Analyzed replay")}</h1><p>${app.safe([selectedPlayer?.name || selectedPlayer?.display_name, app.formatDuration(duration)].filter(Boolean).join(" · "))}</p></div>
      <div class="button-row">
        ${observed && !lesson && !sessionFallback ? `<a class="button primary" href="${app.routePath("video", caseId)}">Video lesson</a>` : ""}
        ${observed && selectedPid && !sessionFallback && !selectionRecoveryRequired ? `<a class="button secondary" href="#/compare?case=${encodeURIComponent(caseId)}">Compare openings</a>` : ""}
        <button class="button secondary" id="replayImportAnother">Import replay</button>
      </div>
    </section>

    ${app.resourceIssueMarkup(["players"])}
    ${selectionRecoveryRequired ? '<section class="notice warn" role="status"><strong>Replay identity needs to be selected again.</strong> The previously stored player record is no longer present in this analysis. Replay facts remain available; personal coaching is withheld until you choose a current player below.</section>' : ""}
    ${synthetic ? '<section class="notice warn" role="status"><strong>Synthetic demo · tutorial authority only.</strong> Generated values remain labeled synthetic. Import a real .SC2Replay before activating replay-derived personal coaching.</section>' : !observed ? '<section class="notice warn" role="status"><strong>Evidence authority unresolved.</strong> Personal coaching remains withheld until this case can be identified as observed replay evidence.</section>' : ""}
    ${sessionFallback ? '<section class="notice warn" role="status"><strong>Showing session-only analysis.</strong> The saved case could not be refreshed. Saved learning and personal coaching are withheld until the case loads again.</section>' : ""}

    ${selectedPid && observed && !sessionFallback && !selectionRecoveryRequired ? '<section id="leagueReview" aria-label="Performance checkpoint"></section>' : ""}
    ${selectedPid ? replayAutopsyMarkup(analysis, learning, autopsyDrill, app, observed && !sessionFallback ? economy?.fact_envelope?.resource_samples || [] : null) : `<section class="panel"><header class="panel-head"><div><h2>Which player are you?</h2><p>Choose your player to review their replay evidence.</p></div></header>${playerRows(players, selectedPid, app)}</section>`}
    ${selectedPid && observed && !sessionFallback ? clipMarkup(learning?.clip_moments, app) + postgameMarkup(analysis, learning, app) : ""}
    ${economy ? economyTimingMarkup(economy) : ""}

    <details class="replay-disclosure" id="replayPlayerDetails"><summary>${selectedPid ? "Replay details and change player" : "Replay details"}</summary><div class="replay-disclosure-body"><section class="summary-grid replay-summary">
      <article class="summary-card"><span>Map</span><strong style="font-size:19px">${app.safe(map)}</strong><small>${synthetic ? "synthetic fixture metadata" : "observed metadata"}</small></article>
      <article class="summary-card"><span>Duration</span><strong>${app.safe(app.formatDuration(duration))}</strong><small>game time</small></article>
      <article class="summary-card"><span>Patch / version</span><strong style="font-size:17px">${app.safe(patch)}</strong><small>comparison compatibility input</small></article>
      <article class="summary-card"><span>Storage</span><strong style="color:var(--green);font-size:19px">Local case</strong><small>${app.safe(manifest.source_filename || "replay.SC2Replay")}</small><small>${app.safe(caseId)}</small></article>
    </section>${selectedPid ? playerRows(players, selectedPid, app) : ""}</div></details>

    ${autopsyDrill ? '<details class="replay-disclosure"><summary>Practice target evidence</summary><div class="replay-disclosure-body">' : ""}
    ${sessionFallback ? '<section class="panel coach-read is-withheld"><header class="panel-head"><div><span class="eyebrow">Coach read</span><h2>Saved learning is unavailable.</h2><p>This temporary session analysis can show parser facts, but it cannot stand in for the stored case learning record.</p></div><span class="badge warn">Withheld</span></header></section>' : coachRead(analysis, caseId, selectedPid, learning, app, { showActivation: !autopsyDrill })}
    ${autopsyDrill ? "</div></details>" : ""}

    ${sessionFallback ? "" : followupMarkup(followup, activeDrill, app)}

    ${selectedPid ? `<details class="replay-disclosure"><summary><span><strong>Inspect ${synthetic ? "tutorial data" : "replay evidence"}</strong><small>Normalized facts and structured timeline events</small></span><span class="badge ${synthetic ? "warn" : ""}">${synthetic ? "Synthetic + derived" : "Observed + derived"}</span></summary><div class="replay-disclosure-body">${hardDataPanel(analysis, selectedPid, app, learning)}<section class="panel"><header class="panel-head"><div><h2>${synthetic ? "Tutorial timeline data" : "Replay timeline intelligence"}</h2><p>Structured events available from the current parser result.</p></div></header>${evidenceMoments(analysis, selectedPid, app)}</section></div></details>` : '<section class="panel"><p class="notice warn"><strong>Personal analysis withheld.</strong> Select your replay player above to open normalized hard data, learning fingerprint, and practice guidance.</p></section>'}

    ${selectedPid ? `<details class="replay-disclosure"><summary><span><strong>Why this recommendation is bounded</strong><small>Reference compatibility, provenance, and withheld claims</small></span><span class="badge warn">Inspect limits</span></summary><div class="replay-disclosure-body">${playersKnown ? referenceReadiness(analysis, selectedPid, app.state.players, app, manifest) : '<section class="panel"><p class="notice danger"><strong>Reference library unavailable — not empty.</strong> Reference readiness is withheld until local player data can be read.</p></section>'}<section class="panel"><header class="panel-head"><div><h2>Evidence boundary</h2><p>${synthetic ? "Synthetic fixture data remains distinct from observed replay evidence, interpretation, and recommendation." : "Observed replay data is distinct from interpretation and recommendation."}</p></div></header><div class="status-grid"><div class="notice"><strong>${synthetic ? "Synthetic fixture facts" : "Observed replay facts"}</strong><br>Metadata, players, resources, structures, supply-provider events, and parser-exposed events.</div><div class="notice"><strong>Derived</strong><br>Continuity segments, threshold exposure, supply-block windows, and compatibility fields.</div><div class="notice warn"><strong>Withheld when unsupported</strong><br>Intent, causality, exact queued-unit delay, utilization without producer cycles, personal coaching from synthetic data, and master comparison.</div></div></section></div></details>` : ""}`;

  root.querySelector("#replayImportAnother")?.addEventListener("click", app.chooseReplay);
  const stats = root.querySelector("#autopsyStatsPanel");
  root.querySelector("#autopsyStatsToggle")?.addEventListener("click", (event) => {
    const toggle = event.currentTarget;
    stats.hidden = !stats.hidden;
    toggle.setAttribute("aria-expanded", String(!stats.hidden));
    toggle.textContent = stats.hidden ? "Show replay stats" : "Hide replay stats";
  });
  const economyReview = root.querySelector("#economyTimingReview");
  economyReview?.addEventListener("toggle", function loadTiming() {
    if (!economyReview.open) return;
    economyReview.removeEventListener("toggle", loadTiming);
    const envelope = economy.fact_envelope;
    if (manifest.matchup?.startsWith("3v3")) {
      economyReview.querySelector("#replayBuildOrders").textContent = "The build library covers 1v1 openings. Team timings are not scored against them.";
      return;
    }
    mountBuildOrders(economyReview.querySelector("#replayBuildOrders"), app, {
      evidence: {
        evidenceClass,
        race: envelope?.player?.race,
        matchup: envelope?.player?.matchup,
        events: envelope?.events,
      },
    });
  });
  root.querySelector("#syntheticImportReplay")?.addEventListener("click", app.chooseReplay);
  const activateDrill = () => {
    const drill = autopsyDrill || correctionDrill(analysis, caseId, selectedPid, learning, manifest);
    if (!drill) return;
    try {
      app.setActiveDrill(drill);
      app.toast(`${drill.title} is now your active practice target.`);
      app.navigate("practice");
    } catch (error) {
      app.showMessage("Practice target could not be saved", `<p>${app.safe(error.message || error)}</p><p>Your previous active target was not changed.</p>`, "Local practice storage");
    }
  };
  root.querySelector("#activateCorrection")?.addEventListener("click", activateDrill);
  root.querySelector("#autopsyDrill")?.addEventListener("click", activateDrill);
  mountScorecard(root, app, learning, caseId);
  mountCheckpoint(root, analysis, selectedPlayer, learning?.clip_moments, learning?.first_gaps);
  if (learning?.clip_moments?.length) void captureClips(root, app, caseId, selectedPid, learning.clip_moments);
  root.querySelector("#autopsyPostgame")?.addEventListener("click", () => {
    const heading = root.querySelector("#postgameTitle");
    heading?.focus({ preventScroll: true });
    heading?.scrollIntoView({ block: "center" });
  });
  root.querySelector("#autopsyReview")?.addEventListener("click", () => {
    const target = root.querySelector("#autopsyChain");
    if (!target) return;
    target.open = true;
    target.querySelector("summary")?.focus({ preventScroll: true });
    target.scrollIntoView({ block: "start" });
  });
  root.querySelector("#autopsyCompare")?.addEventListener("input", (event) => {
    const input = event.currentTarget;
    root.querySelector(".autopsy-theater")?.style.setProperty("--split", `${input.value}%`);
    input.setAttribute("aria-valuetext", `${input.value}% player view`);
  });
  app.wireResourceRetry(root);
  root.querySelector("#reviewPlayerSelection")?.addEventListener("click", () => {
    const details = root.querySelector("#replayPlayerDetails");
    details.open = true;
    details.querySelector("[data-replay-player][aria-pressed=true]")?.focus();
  });
  root.querySelectorAll("[data-replay-player]").forEach((button) => button.addEventListener("click", async () => {
    try {
      button.disabled = true;
      await app.setReplayPlayer(caseId, button.dataset.replayPlayer);
      if (token !== app.state.routeToken) return;
      if (!lesson) app.toast("Replay player selected. Personal coaching recalculated from that player's facts.");
      await render({ root, route, app, lesson });
      root.querySelector("#autopsyTitle")?.focus();
    } catch (error) {
      app.showMessage("Replay player could not be saved", `<p>${app.safe(error.message || error)}</p><p>Personal coaching remains withheld.</p>`, "Replay identity");
    }
  }));
  if (selectedPid && !sessionFallback) {
    const second = root.querySelector(".replay-autopsy")?.dataset.captureSecond;
    if (second) void hydrateAutopsyFrames(root, app, caseId, selectedPid, second, observed, analysis.source?.parser);
  }
}
