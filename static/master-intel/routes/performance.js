import { resolveLessonCheck, resolveTeamPlan, TEAM_REVIEW } from "./practice.js";
import { isLessonFocus, replayStamp } from "./lesson-followup.js";
import { correctionDrill, objectiveMarkup, mountScorecard } from "./replay.js";

const codes = Object.keys(TEAM_REVIEW);
const label = code => TEAM_REVIEW[code][0];
const replay = id => "#/replay/" + encodeURIComponent(id);
const result = value => value === true ? "Seen" : value === false ? "Absent" : "Unmeasured";

function trend(code, games) {
  const values = games.map(game => game.signals[code]);
  const measured = values.filter(v => typeof v === "boolean");
  const seen = measured.filter(Boolean).length;
  const change = measured.length < 2 ? "Need two readings"
    : measured.at(-1) ? measured.at(-2) ? "Seen again" : "Appeared"
    : measured.at(-2) ? "Absent this time" : "Absent twice";
  const x = i => values.length === 1 ? 160 : 12 + i * 296 / (values.length - 1);
  const y = v => v ? 11 : 45;
  const lines = [];
  const marks = values.map((value, i) => {
    if (typeof value !== "boolean") return `<path d="M${x(i)-6} 28h12" stroke="var(--muted)" stroke-width="3"/>`;
    if (typeof values[i-1] === "boolean") lines.push(`M${x(i-1)} ${y(values[i-1])} L${x(i)} ${y(value)}`);
    return value
      ? `<rect x="${x(i)-5}" y="6" width="10" height="10" fill="var(--amber)"/>`
      : `<circle cx="${x(i)}" cy="45" r="5" fill="var(--cyan)"/>`;
  });
  const count = measured.length ? `${seen} of ${measured.length}` : "No readings";
  return `<div class="performance-trend">
    <div><strong>${label(code)}</strong><small>${measured.length ? change : "Unmeasured"}</small></div>
    <svg viewBox="0 0 320 56" role="img" aria-label="${label(code)}, oldest first: ${values.map(result).join(", ")}">
      <path d="M6 11H314 M6 45H314" stroke="var(--line)" stroke-dasharray="3 4"/>
      <path d="${lines.join(" ")}" stroke="var(--line-strong)" stroke-width="2"/>${marks.join("")}
    </svg><strong>${count}</strong></div>`;
}

function trends(games, app) {
  if (!games.length) return '<p>Check the selected player, replay date and opening coverage to start a comparison.</p>';
  return `<p>First five minutes · Oldest to newest · ${games.length} ${games.length === 1 ? "game" : "games"}</p>
    <div class="performance-key"><span>■ Seen</span><span>● Absent</span><span>— Unmeasured</span></div>
    ${codes.map(code => trend(code, games)).join("")}
    <p class="evidence-note">Counts use measured games only. Changes compare the last two readings. This chart shows up to eight matching games. Priorities can use a longer history.</p>
    <details><summary>View game results and replays</summary>
      <div class="performance-table" tabindex="0" role="region" aria-label="Game results">
        <table><caption>Opening issues by game, oldest first</caption>
        <thead><tr><th scope="col">Replay</th>${codes.map(c => `<th scope="col">${label(c)}</th>`).join("")}</tr></thead>
        <tbody>${games.map(g => `<tr><th scope="row"><a href="${replay(g.case_id)}">${app.safe(app.formatDate(g.played_at))}</a></th>
          ${codes.map(code => `<td>${result(g.signals[code])}</td>`).join("")}</tr>`).join("")}</tbody></table>
      </div></details>`;
}

function weeklyMarkup(plan, saved, app) {
  const date = new Intl.DateTimeFormat(undefined, {month:"short", day:"numeric"});
  const messages = {
    start: "Start with the first session.",
    repeat: "Repeat the check in your next matching game.",
    retry: "Rehearse the missed decision before your next game.",
    hold: "Confirm the last attempt if you can. An unknown result breaks the streak.",
    advance: plan.next ? "Ready to advance · " + plan.next.title : "Goal reached. Keep this habit while you collect more evidence."
  };
  const target = plan.next || plan.focus;
  const aligned = saved && saved.domain === target.domain && saved.code === target.code;
  return `<span class="eyebrow">Weekly training · ${date.format(plan.weekStart)} – ${date.format(plan.weekEnd)}</span>
    <h2>${app.safe(plan.focus.title)}</h2>
    <p><strong>Weekly goal</strong> · Complete this check twice in a row. ${app.safe(plan.focus.measure)}</p>
    <progress max="2" value="${Math.min(2, plan.streak)}" aria-label="Consecutive weekly completions"></progress>
    <p>${plan.streak} consecutive · ${plan.completed} completed · ${plan.missed} missed · ${plan.unknown} unknown</p>
    <p role="status"><strong>${app.safe(messages[plan.stage])}</strong></p>
    <ol>
      <li><strong>Replay rehearsal</strong><p>${app.safe(plan.sessions[0])} Pause at the decision and say what you will do next.</p></li>
      <li><strong>First practice game</strong><p>${app.safe(plan.sessions[1])} Import the replay and record the result before playing again.</p></li>
      <li><strong>Consistency game</strong><p>Repeat the same decision in a second match. ${app.safe(plan.sessions[2])} Report the result to update your streak.</p></li>
    </ol>
    <p class="evidence-note">${saved ? aligned ? "Tracking this recommendation for your next matching game." :
      "Your saved objective stays active. Revisit this plan after your next report." :
      "Choose Track this objective above before playing."} Progress uses matching player reports by game date, Monday through Sunday in local time.</p>`;
}

function progressReport({entries, completed, missed, unknown, rate, priorities}, app, id) {
  if (!entries.length) return "<p>Track an objective, then open your next matching replay to start your history.</p>";
  const date = game => app.safe(app.formatDate(game.played_at));
  const focus = priorities.find(p => p.outcome === "Missed" || (p.missed >= 2 && p.streak < 2));
  const colors = {Completed:"var(--green)", Missed:"var(--amber, #ffd166)", Unknown:"#91a9b6"};
  const recent = entries.slice(-20);
  const answered = completed + missed;
  return `<p>${date(entries[0].game)} – ${date(entries.at(-1).game)} · ${entries.length} follow-ups</p>
    <h3>${rate === null ? "No confirmed reports" : rate + "% completion · " + completed + " of " + answered + " confirmed"}</h3>
    <p>${completed} completed · ${missed} missed · ${unknown} unknown. Unsure and missing reports stay out of the rate.</p>
    <svg aria-hidden="true" viewBox="0 0 400 36" width="100%" style="max-width:640px;display:block">
      ${recent.map(({outcome},i) => `<text x="${10+i*20}" y="24" text-anchor="middle" font-size="19" fill="${colors[outcome]}">${outcome === "Completed" ? "✓" : outcome === "Missed" ? "×" : "–"}</text>`).join("")}
    </svg>
    <small>Latest ${recent.length}, oldest first · ✓ Completed · × Missed · – Unknown</small>
    <h3>Training priorities</h3>
    <p>${focus ? `Review ${app.safe(focus.title)}. ${focus.missed >= 2 ? "Compare your last two misses and rehearse the decision they share." : "Replay the latest miss and pick one cue to act on earlier."}` :
      "No outstanding setback to prioritize. Follow the next game objective above."}</p>
    <ul>${priorities.map(p => `<li><strong>${app.safe(p.title)}</strong> · ${p.completed} completed · ${p.missed} missed · Latest report · ${p.outcome}
      ${p.streak >= 2 ? ` · Sustained progress across ${p.streak} consecutive completed checks` : p.missed >= 2 ? " · Recurring setback" : ""}</li>`).join("")}</ul>
    <p class="evidence-note">History uses up to 100 local objectives in matching games. Two misses flag a setback. Two consecutive completions of the same check show sustained progress. These are player reports. Replay cues are listed separately.</p>
    <details><summary>Review results by game</summary>
      <div class="performance-table" tabindex="0" role="region" aria-label="Objective history">
        <table><caption>Objective follow-ups, newest first</caption>
        <thead><tr><th scope="col">Game</th><th scope="col">Objective</th><th scope="col">Report</th><th scope="col">Replay cue</th></tr></thead>
        <tbody>${entries.reverse().map(({game,title,outcome,cue}) => `<tr><th scope="row"><a href="${replay(game.case_id || id)}">${date(game)}</a></th><td>${app.safe(title)}</td><td>${outcome}</td><td>${result(cue)}</td></tr>`).join("")}</tbody></table>
      </div></details>`;
}

function teamworkDrill(plan, patterns, games, app) {
  const focus = patterns.find(p => p.key === plan?.key);
  if (!focus) return "";
  const next = patterns.find(p => p.key === plan.next_key);
  const retry = {
    split: "For the first push only, name one target and wait for a teammate to confirm it.",
    late: "Use a three-second countdown after both armies reach the staging point.",
    isolated: "Before the first engagement, locate one ally and move alongside them."
  };
  const steps = {
    practice: ["Start this drill", focus.drill],
    retry: ["Pattern returned", retry[focus.key]],
    repeat: ["Repeat once more", focus.drill],
    hold: ["Waiting for a comparable exchange", focus.drill],
    review: next ? ["Try next · " + next.title, next.drill]
      : ["Ready to maintain", "Keep the habit. No other recurring cue appeared in the latest game."]
  };
  const [title, action] = steps[plan.stage];
  return `<h3>Teamwork drill · ${focus.title}</h3>
    <progress max="2" value="${plan.streak}" aria-label="Consecutive games without the teamwork cue"></progress>
    <p>${plan.streak} of 2 consecutive games without this cue. A repeat or missing evidence resets the count.</p>
    <p><strong>${title}</strong> · ${action}</p>
    <details><summary>Check drill history</summary>
      <p>Two games with the same cue start a drill. Progress requires complete exchanges with personal losses${focus.key === "split" ? " and personal kills" : focus.key === "late" ? " and a nearby allied kill" : ""}. This suggestion leaves your Practice selection unchanged.</p>
      <ol>${games.map(g => {
        const status = Number.isFinite(g.teamwork?.[focus.key]) ? "Cue seen"
          : g.teamwork_eligible?.includes(focus.key) ? "Cue absent" : "Insufficient evidence";
        return `<li><a href="${replay(g.case_id)}">${app.safe(app.formatDate(g.played_at))}</a> · ${status}</li>`;
      }).join("")}</ol>
    </details>`;
}

function teamwork(games, app, plan) {
  const measured = games.filter(g => g.teamwork);
  const patterns = [
    ["split", "Split attacks", "You scored a kill during possible isolation while an ally scored a kill over 50 map units from the first casualty.", "Before moving out, agree on one target or call the split and set a retreat signal."],
    ["late", "Check attack timing", "The first nearby allied kill came at least 10 tracker seconds into an exchange with personal losses.", "Ping a staging point and wait for a ready call before committing."],
    ["isolated", "Possible isolation", "You lost units without nearby allied kills or losses.", "Check the minimap before contact. If allies are far away, regroup before taking the fight."],
  ].map(([key, title, reason, drill]) => ({
    key, title, reason, drill, hits: measured.filter(g => Number.isFinite(g.teamwork[key]))
  })).filter(p => p.hits.length >= 2).sort((a,b) => b.hits.length - a.hits.length);
  return `<section class="panel"><h2>Teamwork across games</h2>
    ${plan ? `<details><summary>Teamwork drill and progress</summary>${teamworkDrill(plan, patterns, games, app)}</details>` : ""}
    <p>${measured.length} of ${games.length} matching games have usable exchanges. Each pattern counts once per game. Patterns can overlap.</p>
    ${patterns.length ? patterns.map(({key,title,reason,hits}) => `
      <h3>${title} · ${hits.length} of ${measured.length} games</h3>
      <p>${reason}</p>
      <details><summary>Review exchanges</summary><ul>${hits.map(g => {
        const t = g.teamwork[key];
        return `<li><a href="${replay(g.case_id)}">${app.safe(app.formatDate(g.played_at))} · ${Math.floor(t/60)}:${String(t%60).padStart(2,"0")} tracker</a></li>`;
      }).join("")}</ul></details>`).join("") :
      `<p>${measured.length < 2 ? "Select yourself in two matching 3v3 replays with combat tracking." : "No pattern repeated in two games. Keep checking in before each push."}</p>`}
    <p class="evidence-note">Only the top three exchanges per game are reviewed. Kill timing and casualty locations cannot establish arrival time, intent or lack of support.</p></section>`;
}

function training(app, drill, history, games) {
  const ids = new Set(games.map(g => g.case_id));
  const rows = history.replayFollowups.filter(row => row.teamComparisonVersion === 1
    && codes.includes(row.focusCode) && ["needs-report", "not-observed"].includes(row.status)
    && (drill || ids.has(row.targetCaseId) && ids.has(row.sourceCaseId)));
  const decision = drill && app.getPracticeDecision();
  const entry = (date, title, detail, id) => `<li><span>${app.safe(app.formatDate(date))}</span>
    <div><strong>${app.safe(title)}</strong><small>${app.safe(detail)}</small></div>
    ${id ? `<a href="${replay(id)}">Open replay</a>` : ""}</li>`;
  return `<section class="panel performance-log"><h2>Training history</h2>
    ${decision ? `<p>${decision.action === "kept" ? "Kept the current drill" : "Replaced " + app.safe(decision.previousTitle)} · ${app.safe(app.formatDate(decision.recordedAt))}</p>` : ""}
    ${!history.replayFollowupsAvailable ? "<p>Local follow-up history is unavailable.</p>" : ""}
    ${drill || rows.length ? `<ol>${rows.reverse().map(row => entry(row.targetPlayedAt, label(row.focusCode), row.title, row.targetCaseId)).join("")}
      ${drill ? entry(drill.sourcePlayedAt, drill.title, "Original replay", drill.sourceCaseId) : ""}</ol>`
      : "<p>No saved training attempts for these games. Choose a practice target in Replay Autopsy to start tracking.</p>"}
    </section>`;
}

export async function render({root, app, route}) {
  const active = app.getActiveDrill();
  if (isLessonFocus(active) && route.query?.get("mode") !== "team") {
    const history = app.getPracticeHistory(active);
    const check = await resolveLessonCheck(app, active, history, route);
    if (app.state.activeRoute !== route) return;
    root.innerHTML = `<header class="route-head compact"><div><span class="eyebrow">Personal · 1v1</span><h1>Performance</h1></div>
      <div class="button-row"><a class="button secondary" href="#/performance?mode=team">View 3v3</a>
        <a class="button secondary" href="#/practice">Back to Practice</a></div></header>
      <section class="panel performance-focus">
        <span class="eyebrow">${app.safe(active.title)}</span>
        <h2>${app.safe(check.title)}</h2><p>${app.safe(check.detail)}</p>
        ${history.replayFollowupsAvailable ? "" : '<p class="notice warn">Local replay history is unavailable.</p>'}
        <div class="button-row"><a class="button secondary" href="${replay(active.sourceCaseId)}">Original replay · ${app.safe(app.formatDate(replayStamp(active.sourcePlayedAt)))}</a>
        ${check.targetId ? `<a class="button secondary" href="${replay(check.targetId)}">Comparison replay${check.playedAt ? " · " + app.safe(app.formatDate(check.playedAt)) : ""}</a>` : ""}
        <button class="button primary" id="performanceImport">Import next replay</button></div>
        <p class="evidence-note">Compare the same player name, race, matchup, map and patch in a later 1v1. Player selections are self-reported. A replay cannot show whether you followed the drill.</p>
      </section>`;
    root.querySelector("#performanceImport").addEventListener("click", app.chooseReplay);
    return;
  }
  const drill = active?.sourceMatchup?.startsWith("3v3") ? active : null;
  const history = app.getPracticeHistory(drill);
  const latest = drill && history.replayFollowups.at(-1);
  let id = latest?.targetCaseId || drill?.sourceCaseId;
  if (!id) {
    const {games} = await app.api.recent(100);
    const teams = games.filter(g => g.team_played_at).sort((a,b) => Date.parse(b.team_played_at) - Date.parse(a.team_played_at));
    id = (teams.find(g => g.team_player_selected) || teams[0])?.case_id;
  }
  const data = id && await app.api.caseDetail(id);
  const header = `<header class="route-head compact"><div><span class="eyebrow">Personal · 3v3</span><h1>Performance</h1></div>
    <a class="button secondary" href="#/practice">Back to Practice</a></header>`;
  const pid = data?.selected_player_pid;
  const player = data?.analysis?.players?.find(p => String(p.pid) === String(pid));
  const valid = player && data.selection_authority === "player_report" && (data.learning?.team_matchup || data.learning?.team_objective)
    && (!drill || (String(pid) === (latest?.targetPlayerPid || drill.playerPid)
      && data.analysis.source?.digest_sha256 === (latest?.targetDigest || drill.sourceDigest)));
  if (!valid) {
    if (app.state.activeRoute !== route) return;
    root.innerHTML = header + `<section class="panel"><h2>${id ? "Check your player" : "Start with a 3v3 replay"}</h2>
      <p>${id ? "Confirm your player in a saved 3v3 with data through 5:00 to see personal trends." : "Import a game and select yourself to see your opening and choose a drill."}</p>
      ${id ? `<a class="button primary" href="${replay(id)}">Review replay</a>` : ""}
      <button id="performanceImport" class="button secondary">Import replay</button></section>`;
    root.querySelector("#performanceImport").addEventListener("click", app.chooseReplay);
    return;
  }
  const {analysis, learning, manifest} = data;
  const objective = learning.team_objective;
  const games = (learning.team_trends || []).map(g => ({...g, case_id:g.case_id || id}));
  const plan = objective && !drill ? null : await resolveTeamPlan(app, drill, history, id, data);
  const suggested = objective ? null : correctionDrill(analysis, id, pid, learning, manifest);
  const title = plan?.title || drill?.title || suggested?.title || "Review your opening";
  const action = plan?.instruction || drill?.target || suggested?.target || "No specific correction is supported. Check the replay before changing your build.";
  if (app.state.activeRoute !== route) return;
  root.innerHTML = header + `<div class="performance">
    <p class="performance-player">${app.safe(player.name)} · ${app.safe(player.race)} · ${app.safe(analysis.replay.map)} · ${app.safe(learning.team_matchup || "3v3")} · ${app.safe(app.formatDate(analysis.replay.date))}</p>
    <div class="performance-main">
      <section class="panel performance-focus">
        ${objective ? `<div data-objective tabindex="-1">${objectiveMarkup(objective, app)}</div>
          <a class="button primary" href="${replay(id)}">Review source replay</a>` : ""}
        ${objective && drill ? "<details><summary>Saved opening plan</summary>" : ""}
        ${!objective || drill ? `<span class="eyebrow">${plan?.caseId ? "Suggested change" : drill ? "Active plan" : "Suggested priority"}</span>
        <h2>${app.safe(title)}</h2><p>${app.safe(action)}</p>
        ${drill ? `<div><small>Current drill</small><strong>${app.safe(drill.title)}</strong></div>` : ""}
        ${plan?.stage ? `<progress max="2" value="${plan.streak}" aria-label="Progress to drill review"></progress>
          <p>${plan.streak} of 2 consecutive comparable games without this issue. ${plan.streak === 2 ? "Ready for review." : "Reach two to review your focus."}</p>` : ""}
        <a class="button primary" href="${drill && !plan?.caseId ? "#/practice" : replay(plan?.caseId || id)}">${drill && !plan?.caseId ? "Continue training" : "Review priority"}</a>` : ""}
        ${objective && drill ? "</details>" : ""}
      </section>
      <section class="panel"><h2>Weakness trends</h2>${trends(games, app)}</section>
    </div>
    <section id="weeklyTraining" class="panel" hidden></section>
    <section class="panel"><h2>Objective progress</h2>
      <div id="objectiveProgress" aria-live="polite">Matching scorecards unavailable.</div></section>
    ${teamwork(games, app, learning.teamwork_plan)}${training(app, drill, history, games)}
  </div>`;
  mountScorecard(root, app, learning, id, (report, week, saved) => {
    const training = root.querySelector("#weeklyTraining");
    training.hidden = false;
    training.innerHTML = weeklyMarkup(week, saved, app);
    root.querySelector("#objectiveProgress").innerHTML = progressReport(report, app, id);
  });
}
