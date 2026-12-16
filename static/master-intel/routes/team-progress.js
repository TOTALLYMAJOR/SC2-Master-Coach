// Pair only adjacent compatible games. A later answer cannot fill a missing check.
export function summarizeProgress(games, rows, player) {
  const entries = [], groups = new Map();
  let completed = 0, missed = 0;
  for (let i = 1; i < games.length; i++) {
    const source = games[i - 1], game = games[i];
    if (!source.digest || !game.digest || source.digest === game.digest ||
        !(Date.parse(game.played_at) > Date.parse(source.played_at))) continue;
    const matches = rows.filter(r => r?.player === player && r.digest === source.digest &&
      r.caseId === source.case_id && Date.parse(r.played_at) === Date.parse(source.played_at));
    if (matches.length !== 1) continue;
    const {objective, results} = matches[0];
    if (!objective?.code || !objective.domain) continue;
    const {code, domain, title} = objective;
    const key = domain + "/" + code;
    const group = groups.get(key) || {domain, code, title, missed:0, completed:0, streak:0};
    const answer = results?.[game.digest];
    const outcome = answer === "yes" ? "Completed" : answer === "no" ? "Missed" : "Unknown";
    if (answer === "yes") {
      completed++;
      group.completed++;
      group.streak++;
    } else {
      group.streak = 0;
      if (answer === "no") {
        missed++;
        group.missed++;
      }
    }
    const cue = domain === "economy" ? game.signals?.[code] : domain !== "teamwork" ? null
      : Number.isFinite(game.teamwork?.[code]) ? true : game.teamwork_eligible?.includes(code) ? false : null;
    entries.push({game, title, outcome, cue, objective});
    groups.set(key, {...group, title, outcome, last:i});
  }
  const answered = completed + missed;
  return {completed, missed, unknown: entries.length - answered, entries,
    rate: answered ? Math.round(100 * completed / answered) : null,
    priorities: [...groups.values()].sort((a,b) => b.missed - a.missed || b.last - a.last)};
}

export function weeklyPlan(entries, objective, now = new Date()) {
  const weekStart = new Date(now);
  weekStart.setHours(0, 0, 0, 0);
  weekStart.setDate(weekStart.getDate() - (weekStart.getDay() + 6) % 7);
  const weekEnd = new Date(weekStart);
  weekEnd.setDate(weekStart.getDate() + 6);
  const weekly = [], history = new Map();
  const key = goal => goal.domain + "/" + goal.code;
  for (const entry of entries) {
    const time = Date.parse(entry.game.played_at);
    if (!Number.isFinite(time) || time > now || !entry.objective?.code) continue;
    if (time >= weekStart) {
      weekly.push(entry);
      continue;
    }
    const id = key(entry.objective);
    const row = history.get(id) || {missed:0, streak:0};
    row.streak = entry.outcome === "Completed" ? row.streak + 1 : 0;
    if (row.streak >= 2) row.missed = 0;
    if (entry.outcome === "Missed") Object.assign(row, {missed:row.missed + 1, time, goal:entry.objective});
    history.set(id, row);
  }
  const setbacks = [...history.values()].filter(row => row.missed >= 2)
    .sort((a,b) => b.missed - a.missed || b.time - a.time);
  const focus = weekly[0]?.objective || setbacks[0]?.goal || objective;
  if (!focus) return null;
  let completed = 0, missed = 0, unknown = 0, streak = 0, stage = "start";
  for (const entry of weekly) {
    if (key(entry.objective) !== key(focus)) continue;
    if (entry.outcome === "Completed") {
      completed++;
      streak++;
      stage = streak >= 2 ? "advance" : "repeat";
    } else {
      streak = 0;
      if (entry.outcome === "Missed") { missed++; stage = "retry"; }
      else { unknown++; stage = "hold"; }
    }
  }
  const next = stage === "advance" ? [objective, ...setbacks.map(row => row.goal)]
    .find(goal => goal && key(goal) !== key(focus)) || null : null;
  const cue = {
    economy: "Pick one opening checkpoint and note your workers, free supply and bank.",
    composition: "Scout before your next production cycle and name the threat you see.",
    engagement: "Mark one safe retreat point before first contact.",
    teamwork: "Ping a staging point and wait for an ally to confirm.",
    baseline: "Call one rally point before the first push."
  }[focus.domain] || "Choose one moment to check in the next replay.";
  const sessions = [
    stage === "hold" ? "Review the last replay and report the check only if you can confirm it."
      : stage === "retry" ? "Narrow the retry to one decision. " + cue
      : stage === "repeat" ? "Repeat your successful check. " + cue
      : stage === "advance" ? "Review what worked in both games. " + cue : cue,
    next ? "Try the next focus. " + (next.action || next.title) : focus.action || focus.title,
    (next || focus).measure || "Record whether you completed the check after the game."
  ];
  return {weekStart, weekEnd, focus, completed, missed, unknown, streak, stage, sessions, next};
}
