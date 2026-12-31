import { mountOpening } from "./opening.js";
import { localReport, defaultLeague } from "./local-report.js";
import { checkpoint, checkpointPlayer, coaching, leagues, comparison, historicalComparison, raceReference, timedComparison } from "./league-coach.js";

function clock(n) {
  return Math.floor(n / 60) + ":" + String(n % 60).padStart(2, "0");
}

function timeTable(host,analysis,player,minute,metrics) {
  const panel = host.querySelector('[data-phase="'+(minute===10 ? "Midgame" : "Late game")+'"]');
  if (!panel || analysis.replay.duration_seconds < minute*60) return;
  const match = timedComparison(localReport,analysis,player,minute);
  const card = document.createElement("div");
  card.className = "lc-clocktable";
  panel.querySelector(".lc-top").after(card);
  if (!match) {
    card.textContent = minute+":00 · No matched comparison for this replay, race and timestamp.";
    return;
  }
  const {groups,mine} = match;
  const details = groups.map(g => `<th scope="col">${g.name}<small>${g.players} players · ${g.games} games</small></th>`).join("");
  const rows = metrics.map(([key,label],i)=>{
    const cells=groups.map(g=>{
      if (!g.values) return `<td>— <small>${g.players} of 10 required</small></td>`;
      const value=g.values[i],d=mine[key]-value;
      return `<td>${value}<small>You ${d>0?"+":""}${d}</small></td>`;
    });
    return `<tr><th scope="row">${label}</th><td>${mine[key]}</td>${cells.join("")}</tr>`;
  });
  const wider = groups.filter(g=>g.scope==="patch").map(g=>g.name+" ("+g.exact+" same-build players)");
  card.innerHTML = `<table aria-label="${minute}:00 league comparison"><thead><tr><th scope="col">${minute}:00 · ${player.race}</th><th scope="col">You</th>${details}</tr></thead><tbody>${rows.join("")}</tbody></table>
    <small>US random 3v3 · SC2 Pulse · ${wider.length ? "Builds 98310 and 98745 for "+wider.join(" and ")+". Other medians use build 98745." : "Build 98745."} Active players only · One vote each. Match-linked or time-matched ranks, not population averages.</small>`;
  const slider=panel.querySelector("input");
  const i=analysis.analysis_by_player[player.pid].stats.filter(s=>s.second>(minute===10?420:1008) && s.second<minute*84).length;
  const button=document.createElement("button");
  button.type="button";
  button.textContent="Inspect "+minute+":00";
  button.onclick=()=>{slider.value=i;slider.dispatchEvent(new Event("input"));slider.focus();};
  card.append(button);
}

export function mountCheckpoint(root, analysis, player, moments, reviews) {
  const host = root.querySelector("#leagueReview");
  if (!host) return;
  if (!checkpointPlayer(analysis, player?.pid)) {
    host.innerHTML = '<p class="notice">Replay review unavailable. Check the selected player and their tracker samples.</p>';
    return;
  }
  const c = checkpoint(analysis, player.pid);
  if (!c) {
    host.innerHTML = '<p class="notice">Five-minute scorecard unavailable. The opening uses available samples only.</p>';
    mountOpening(host, null, null, analysis, player);
    mountGaps(host, reviews, moments || [], analysis, player.pid);
    wireClips(host,root);
    return;
  }
  const { mine, median, cap, lost, born } = c;
  const key = "sc2:league:v1:" + JSON.stringify([player.name,player.race,analysis.replay.type]);
  const profileLeague = comparison(localReport, analysis, player, c) ? defaultLeague : "";
  let league = profileLeague;
  try { league = localStorage.getItem(key) ?? profileLeague; } catch {}
  if (!leagues.includes(league)) league = "";
  const clips = Array.isArray(moments) ? moments : [];
  const clipAt = second => clips.findIndex(m => m.loops_per_second > 0 &&
    Math.abs(m.event_start_loop / m.loops_per_second - second) < 2);
  const link = (second, label) => {
    const index = clipAt(second);
    return index < 0 ? "" : '<button type="button" data-watch="' + index + '">▶　' + label + ' · ' + clock(Math.floor(second)) + '</button>';
  };
  const metrics = [["food_used","Supply used"],["workers","Workers"],["mineral_rate","Minerals / min"],["minerals","Unspent minerals"]];
  const direct = comparison(localReport,analysis,player,c);
  const race = raceReference(localReport,analysis,player,c);
  const baseline = race?.subjects || direct || historicalComparison(localReport,analysis,player,c);
  const opening = race && timedComparison(localReport,analysis,player,5);
  const subjects = opening ? [baseline[0],...opening.groups] : baseline;
  const ref = opening ? {...race.report, curves:opening.ref.curves, cutoff:opening.ref.cutoff} : race?.report || localReport;
  const worker = ({Terran:"SCV",Protoss:"Probe",Zerg:"Drone"})[player.race] || "worker";
  const reference = subjects ? `<div class="lc-tag lc-context">US ${ref.race || "Terran"}　 /　 3v3　 /　 ${ref.patch}</div>
    <small>${direct ? "Local median" : "Historical reference · player overlap unknown"} · ${subjects[0].players} players across ${subjects[0].games} earlier matches. One vote per player. Mixed ranks.</small>
    <small>Gold · ${subjects[1].players} players in ${subjects[1].games} games　 /　 Platinum · ${subjects[2].players} players in ${subjects[2].games} games</small>
    ${opening?.groups?.some(g=>g.scope==="patch") ? "<small>Wider reference · US seasons 68–69, builds 98310 and 98745 for " + opening.groups.filter(g=>g.scope==="patch").map(g=>g.name).join(" and ") + ".</small>" : ""}
    ${ref.source === "SC2 Pulse / US 69 / random 3v3 / bracketed observations" ? `<details><summary>How we matched leagues · SC2 Pulse</summary>
    <small>US random 3v3 · ${ref.cutoff ? "Through " + ref.cutoff.slice(0,10) : "Dec 3–16, 2026"} UTC. ${opening ? "Opening league and later checkpoint samples use match-linked team states or stable rank observations around a match. One vote per active player, minimum ten. Same build unless marked. Broader samples combine seasons 68 and 69 of patch 5.0.17." : "Each player’s league and division stayed the same across two observations with one game added. The first was before the match and within seven days of its end. The next was within ten minutes after it. These are local samples matched by time, without direct match IDs. Some games contribute to both groups."}</small>
    <small>Source · SC2 Pulse · sc2pulse.nephest.com/sc2</small></details>` : ""}
    ${subjects.some(s => !s.values) ? "<small>— means fewer than 10 players or missing evidence.</small>" : ""}` : "";
  const rows = metrics.map(([k,label],index) => {
    const a = mine[k], b = median?.[k], max = Math.max(a,b || 0,1);
    if (subjects) {
      const cells = subjects.map(group => {
        if (!group.values) return `<td>—<span>${group.players < 10 ? group.players + " of 10" : "Unavailable"}</span></td>`;
        const value = group.values[index], delta = a - value;
        return `<td>${value}<span>You ${delta > 0 ? "+" : ""}${delta}</span></td>`;
      });
      return `<tr><th scope="row">${label}</th><td>${a}</td>${cells.join("")}<td>${b ?? "—"}</td></tr>`;
    }
    return `<tr><th scope="row">${label}</th><td>${a}</td><td aria-hidden="true"><i style="width:${100*a/max}%"></i>${median ? '<i style="width:'+100*b/max+'%"></i>' : ''}</td><td>${b ?? "—"}</td></tr>`;
  }).join("");
  const delta = median && mine.food_used - median.food_used;
  const gold = subjects?.[1]?.values;
  const platinum = subjects?.[2]?.values;
  const headline = gold || platinum ? (ref.race || "Terran") + " openings at 5:00" : !median ? "Your opening" : delta === 0 ? "Even on supply" : Math.abs(delta) + " supply " + (delta < 0 ? "below" : "above") + " enemy median";
  host.innerHTML = `<div class="lc-grid">
    <div class="lc-data"><div class="lc-tag">MATCH CHECKPOINT　 /　 ${clock(c.seconds)}</div>
    <h2>${headline}</h2>
    <table class="${subjects ? "lc-peers" : ""}" aria-label="Replay comparison"><thead><tr><th>Metric</th><th>You</th>${subjects ? "<th>Local</th><th>Gold</th><th>Platinum</th>" : "<th></th>"}<th>${c.count === 1 ? "Opponent" : "Enemy median"}</th></tr></thead><tbody>${rows}</tbody></table>
    ${reference}<small>${median ? (c.count === 1 ? "Your opponent" : "Median of " + c.count + " opponents") + " in this match. League only changes the advice." : "Opponent comparison unavailable. Some samples or team details are missing."}</small></div>
    <div class="lc-guide"><div class="lc-top"><label for="lc-league">Coaching league</label><select id="lc-league"><option value="">Unranked</option>${leagues.map(l => '<option>'+l+'</option>').join("")}</select></div>
    <div aria-live="polite"><h3></h3><p class="lc-advice"></p></div>
    ${born !== null ? `<p><b>${clock(c.seconds-60)} – ${clock(c.seconds)}</b>　${born} army units completed, ${lost} lost. Unit counts exclude workers.</p>` : "<p>Unit events unavailable.</p>"}
    ${cap ? `<p><b>${clock(cap.start)} – ${clock(cap.end)}</b>　At the supply cap in consecutive samples. Check when you started adding supply.</p>` : ""}
    ${gold && platinum && mine.workers < Math.min(gold[1], platinum[1]) ? `<p><b>Check ${worker} production</b>　You had ${gold[1]-mine.workers} fewer workers than the Gold median and ${platinum[1]-mine.workers} fewer than Platinum. Review ${worker} losses and production around the supply cap.</p>` : ""}
    <div class="lc-links">${lost ? link(c.firstLoss,"Review fight") : ""}${cap ? link(cap.start,"Supply cap") : ""}</div>
    <small role="status"></small></div></div>`;
  mountOpening(host, ref, subjects, analysis, player);
  for (const minute of [10,15]) timeTable(host,analysis,player,minute,metrics);
  const adviceTitle = host.querySelector("h3");
  const select = host.querySelector("select");
  select.value = league;
  function update() {
    const advice = coaching(c,select.value,player.race);
    adviceTitle.textContent = advice.title;
    host.querySelector(".lc-advice").textContent = advice.action;
  }
  update();
  select.addEventListener("change", () => {
    update();
    const status = host.querySelector('[role="status"]');
    try {
      localStorage.setItem(key,select.value);
      status.textContent = "Saved for this player, race and format on this device.";
    } catch { status.textContent = "Temporary selection. Local storage unavailable."; }
  });
  mountGaps(host,reviews,clips,analysis,player.pid);
  wireClips(host,root);
}

function wireClips(host, root) {
  for (const button of host.querySelectorAll("[data-watch]")) {
    const row = root.querySelectorAll("[data-clip]")[Number(button.dataset.watch)];
    if (!row) { button.hidden = true; continue; }
    button.addEventListener("click", () => {
      row.open = true;
      const jump = row.querySelector("[data-event-jump]");
      if (button.dataset.lead) {
        const slider = row.querySelector("input[type=range]");
        if (slider) {
          slider.value = "0";
          slider.dispatchEvent(new Event("input"));
        }
        delete row.dataset.pendingJump;
        if (slider) row.querySelector("button.primary").click();
        else row.dataset.pendingLead = "true";
      } else if (jump) jump.click();
      else row.dataset.pendingJump = "true";
      ((button.dataset.lead && row.querySelector("button.primary")) || jump || row.querySelector("summary")).focus({preventScroll:true});
      row.scrollIntoView({block:"center"});
    });
  }
}
function mountGaps(host, reviews, clips, analysis, pid) {
  const section = document.createElement("section");
  section.className = "lc-gaps";
  section.innerHTML = '<h3>First sustained gap</h3><p>At least 3 supply or 2 workers below the median for four consecutive samples (about 21 seconds). Each 5-minute block compares you with players still active at its end, up to 15:00.</p>';
  const time = loop => {
    const tenth = Math.round(loop * 10 / 22.4);
    return clock(Math.floor(tenth / 10)) + "." + tenth % 10;
  };
  for (const league of ["Gold","Platinum"]) {
    const g = reviews?.[league];
    const card = document.createElement("article");
    const title = document.createElement("strong");
    title.textContent = league + (g?.loop ? " / " + time(g.loop) : "");
    card.append(title);
    const body = document.createElement("p");
    if (g?.loop) {
      body.textContent = (g.metric === "workers" ? "Workers" : "Supply") + " " + g.actual +
        " vs " + g.median + " median (" + g.players + " players, same " + g.scope +
        "). Confirmed at " + time(g.through) + ".";
      const detail = document.createElement("p");
      detail.textContent = g.observed + ".";
      const action = document.createElement("p");
      action.textContent = "Next game / " + g.action;
      const sequence = document.createElement("p");
      sequence.textContent = gapEvents(analysis,pid,g);
      card.append(body,detail);
      if (sequence.textContent) card.append(sequence);
      card.append(action, gapSamples(analysis,pid,g,time));
      const index = clips.findIndex(m => m.event_start_loop === g.loop && m.event_end_loop === g.through);
      if (index >= 0) {
        const button = document.createElement("button");
        button.dataset.watch = index;
        button.dataset.lead = "true";
        button.type = "button";
        button.textContent = "Watch " + league + " lead-up / " + time(clips[index].start_loop);
        const status = document.createElement("small");
        status.setAttribute("aria-live","polite");
        status.textContent = "Queued for local rendering.";
        card.append(button,status);
      }
    } else {
      body.textContent = g?.through ? "No sustained gap through " + time(g.through) + "." :
        "No supported comparison. Requires selected player, timed 3v3 ladder stats and an earlier matching sample of 10 players.";
      card.append(body);
    }
    section.append(card);
  }
  host.prepend(section);
}

function gapEvents(analysis, pid, gap) {
  const events = analysis.analysis_by_player[pid].combat_events || [];
  const lines = [];
  const inside = e => e.second * 16 >= gap.loop - 336 && e.second * 16 <= gap.through;
  const when = e => "~" + clock(Math.round(e.second * 16 / 22.4));
  for (const e of events.filter(e => inside(e) && e.kind === "died").slice(0, 3)) {
    const killer = e.killer_unit_id && analysis.analysis_by_player[e.killer_pid]?.combat_events?.find(
      b => b.unit_id === e.killer_unit_id && b.kind === "born");
    lines.push(when(e) + " " + e.unit_type + " lost" + (killer ? " to " + killer.unit_type : ""));
  }
  const starts = (analysis.build_events || []).filter(e =>
    String(e.pid) === String(pid) && e.phase === "started" && inside(e));
  for (const e of starts.slice(0,3)) lines.push(when(e) + " " + e.unit + " started");
  return lines.join(" / ");
}

function gapSamples(analysis, pid, gap, time) {
  const details = document.createElement("details");
  const summary = document.createElement("summary");
  summary.textContent = "Inspect replay samples";
  details.append(summary);
  const table = document.createElement("table");
  table.innerHTML = "<thead><tr><th>Clock</th><th>Supply</th><th>Workers</th><th>Minerals</th></tr></thead>";
  const body = table.createTBody();
  for (const s of analysis.analysis_by_player[pid].stats) {
    const loop = s.second * 16;
    if (loop < gap.loop - 320 || loop > gap.through || loop % 160) continue;
    const row = body.insertRow();
    if (loop === gap.loop) row.className = "lc-onset";
    for (const v of [time(loop), s.food_used + "/" + s.food_made, s.workers, s.minerals]) {
      row.insertCell().textContent = v;
    }
  }
  details.append(table);
  return details;
}
