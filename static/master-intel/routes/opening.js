const metrics = ["food_used", "workers", "mineral_rate"];
const labels = ["Supply used", "Active workers", "Minerals / min"];
const colors = ["#65e5ff", "#ffce68", "#d4afff"];

function clock(seconds) {
  const tenths = Math.round(seconds * 10);
  return Math.floor(tenths / 600) + ":" + (tenths % 600 / 10).toFixed(1).padStart(4, "0");
}

// Reviewed local series use 43 Faster checkpoints, with one vote per player.
function validatedSeries(report, subjects) {
  const data = report?.opening;
  if (!data || !subjects?.[1]?.values || !subjects[2]?.values ||
      data.digest !== report.digest || data.pid !== report.pid || data.source !== report.source) return null;
  const groups = [data.You, data.Gold, data.Platinum];
  if (!groups.every((rows,g) => Array.isArray(rows) && rows.length === 43 &&
      rows.every((row,i) => Array.isArray(row) && row.length === 4 && row[0] === (i * 160 || 1) &&
        row.slice(1).every((v,k) => Number.isFinite(v) && v >= 0 &&
          (!g || i !== 42 || v === subjects[g].values[k]))))) return null;
  return groups;
}


export function alignedOpening(report, subjects, stats) {
  const groups = validatedSeries(report, subjects);
  return groups && Array.isArray(stats) && groups[0].every((row,i) =>
    stats[i]?.second === i*10 && metrics.every((k,j) => stats[i][k] === row[j+1])) ? groups : null;
}

import { checkpoint } from "./league-coach.js";

const supply = {Terran:"a Supply Depot", Protoss:"a Pylon", Zerg:"an Overlord"};
const workers = {Terran:"SCVs", Protoss:"Probes", Zerg:"Drones"};

// The historical cohort is frozen. Never reuse the source player's personal series or notes.
export function openingModel(analysis, player, report, subjects) {
  const pid = player?.pid;
  const me = analysis?.players?.find(p => String(p.pid) === String(pid));
  const own = analysis?.analysis_by_player?.[pid];
  if (!me || player.race !== me.race || !Array.isArray(own?.stats) ||
      (own.pid != null && String(own.pid) !== String(pid)) ||
      analysis.source?.evidence_class !== "observed_replay") return null;
  const {duration_seconds:duration, tracker_duration_seconds:tracker} = analysis.replay;
  if (!(duration > 0 && Number.isFinite(tracker))) return null;
  const rates = [1.4,1].filter(rate => Math.abs(duration*rate - tracker) <= 2);
  if (rates.length !== 1) return null;
  const speed = rates[0], end = Math.min(300,duration);
  const rows = own.stats.filter(s => s && s.second <= end*speed + 0.001);
  if (rows.length < 2 || rows.length > 64 || rows.some((s,i) =>
    !Number.isInteger(s.second) || s.second < 0 || (i && s.second <= rows[i-1].second) ||
    ![...metrics,"minerals","food_made"].every(k => Number.isFinite(s[k]) && s[k] >= 0) || !s.food_made)) return null;
  const times = rows.map(s => s.second/speed);
  const points = rows.map(s => [s.second*16,...metrics.map(k => s[k])]);
  const exact = !!report && report.digest === analysis.source.digest_sha256 && String(report?.pid) === String(pid);
  const reviewed = exact && alignedOpening(report,subjects,rows);
  const history = report?.digest !== analysis.source.digest_sha256 && subjects && speed === 1.4 && rows.length === 43 &&
    rows.every((s,i) => s.second === i*10) && validatedSeries(report,subjects);
  const model = {groups:[points], names:["You"], times, end, pid, rate:speed*16, notes:[], tips:[]};
  if (subjects && report?.race === player.race && speed === 1.4 && rows.length === 43 &&
      rows.every((s,i) => s.second === i*10)) {
    for (const [j,label] of ["Gold","Platinum"].entries()) {
      const series = report.curves?.[label], values = subjects[j+1]?.values;
      if (!values || !Array.isArray(series) || series.length !== 43 ||
          !series.every((row,i) => Array.isArray(row) && row.length===4 && row[0]===(i*160 || 1) &&
            row.slice(1).every((v,k) => Number.isFinite(v) && v>=0 && (i!==42 || v===values[k])))) continue;
      model.groups.push(series);
      model.names.push(label);
    }
  }
  if (reviewed || history) {
    model.groups.push(...(reviewed || history).slice(1));
    model.names.push("Gold","Platinum");
  } else if (model.groups.length===1) {
    const enemy = times.map((t,i) => {
      const c = checkpoint(analysis,pid,t);
      return c?.median && c.mine.second === rows[i].second && [points[i][0],...metrics.map(k => c.median[k])];
    });
    if (enemy.every(Boolean)) {
      model.groups.push(enemy);
      model.names.push("Enemy median");
    }
  }
  if (reviewed) return {...model,plan:report.opening.plan,notes:report.opening.notes,initial:22};
  const tips = model.tips;
  const cap = rows.findIndex((s,i) => i && s.food_made < 200 && s.food_used >= s.food_made &&
    rows[i-1].food_used >= rows[i-1].food_made && s.second-rows[i-1].second <= 10);
  if (cap > 0) {
    const s = rows[cap-1];
    tips.push([cap-1, `Capped at ${s.food_used}/${s.food_made} with ${s.minerals} minerals. Check when you started ${supply[me.race] || "adding supply"}. Aim to finish before the last slot fills.`]);
  }
  const events = Array.isArray(own.combat_events) ? own.combat_events : [];
  for (const kind of ["worker","army"]) {
    const losses = events.filter(e => e?.kind === "died" && e.category === kind &&
      String(e.owner_pid) === String(pid) && Number.isFinite(e.second) && e.second >= 0 && e.second <= rows.at(-1).second);
    if (!losses.length) continue;
    const first = Math.min(...losses.map(e => e.second));
    const i = rows.findIndex(s => s.second >= first);
    tips.push([i, `${kind === "worker" ? "Worker" : "Army"} losses in this window · ${losses.length}` +
      (kind === "worker" ? `. Check the first loss. Pull exposed ${workers[me.race] || "workers"} to safety and restart production.` :
        ". Check the first loss. Could you regroup with reinforcements before contact?")]);
  }
  const last = rows.at(-1);
  if (last.minerals >= 400 && last.food_used < last.food_made) {
    const spare = last.food_made - last.food_used;
    tips.push([rows.length-1, `${last.minerals} minerals banked with ${spare} supply free. Check your production queues. If you were saving for an expansion or tech, mark that purchase. Otherwise start the next unit cycle.`]);
  }
  if (!tips.length) {
    const i = rows.reduce((best,s,i) => s.minerals > rows[best].minerals ? i : best,0);
    tips.push([i,`${rows[i].minerals} minerals available. Check for a planned purchase before adding production.`]);
  }
  tips.sort((a,b) => a[0]-b[0]);
  model.initial = tips[0][0];
  return model;
}
// Time windows are review aids. Tracker seconds and replay time use different clocks.
export function laterWindows(analysis, player, rate) {
  const pid = player.pid;
  const own = analysis.analysis_by_player?.[pid];
  const duration = analysis.replay.duration_seconds;
  const speed = rate/16;
  if (analysis.source?.evidence_class !== "observed_replay" || ![16,22.4].includes(rate) ||
      !(Math.abs(duration*speed-analysis.replay.tracker_duration_seconds)<=2) ||
      !Array.isArray(own?.stats) || String(own.pid ?? pid)!==String(pid)) return [];
  const windows = [];
  for (const [title,start,stop] of [["Midgame",300,720],["Late game",720,duration]]) {
    const end = Math.min(stop,duration);
    if (end <= start) continue;
    // The displayed duration is truncated. Preserve the last tracker observation.
    const finalTick = end === duration ? analysis.replay.tracker_duration_seconds : Math.round(end*speed);
    const rows = own.stats.filter(s => s && s.second > Math.round(start*speed) && s.second <= finalTick);
    if (rows.length < 2 || rows.some((s,i) => !Number.isInteger(s.second) ||
        (i && s.second<=rows[i-1].second) ||
        ![...metrics,"minerals","food_made"].every(k => Number.isFinite(s[k]) && s[k]>=0))) continue;
    const times = rows.map(s => Math.min(end,s.second/speed));
    const tips = [];
    const events = (Array.isArray(own.combat_events) ? own.combat_events : []).filter(e =>
      e?.kind==="died" && String(e.owner_pid)===String(pid) && Number.isFinite(e.second) &&
      e.second > Math.round(start*speed) && e.second <= rows.at(-1).second).sort((a,b)=>a.second-b.second);
    for (const type of ["worker","army"]) {
      const losses = events.filter(e => e.category===type);
      let peak=0, first=0, left=0;
      for (let right=0;right<losses.length;right++) {
        while (losses[right].second-losses[left].second>20*speed) left++;
        if (right-left+1>peak) {
          peak=right-left+1;
          first=losses[left].second;
        }
      }
      if (peak < (type==="worker" ? 2 : 4)) continue;
      const i = rows.findIndex(s => s.second>=first);
      tips.push([i, `${peak} ${type==="worker" ? "workers" : "army units"} lost within 20s from about ${clock(first/speed)}. ` +
        (type==="worker" ? `Check the threatened base. Move exposed ${workers[player.race] || "workers"} to safety and check for idle bases.` :
          "Check the approach before the first loss. Compare surviving units and reinforcements before taking another fight.")]);
    }
    const cap = rows.findIndex((s,i) => i && s.food_made>0 && s.food_made<200 && s.food_used>=s.food_made &&
      rows[i-1].food_made>0 && rows[i-1].food_made<200 && rows[i-1].food_used>=rows[i-1].food_made &&
      s.second-rows[i-1].second<=10);
    if (cap>0) tips.push([cap-1,`At the supply limit in adjacent samples. Check if you lost supply or needed ${supply[player.race] || "more supply"} sooner.`]);
    const bank = rows.reduce((best,s,i) => s.food_used < Math.min(200,s.food_made) &&
      (best<0 || rows[best].minerals<s.minerals) ? i : best,-1);
    if (bank>=0 && rows[bank].minerals>=400) {
      const s = rows[bank];
      tips.push([bank,`${s.minerals} minerals banked with ${Math.min(200,s.food_made)-s.food_used} supply free. ` +
        (title==="Midgame" ? "Check your next expansion or tech purchase. If neither is planned, queue units or add production." :
        "Check your reinforcement plan. Keep a replacement reserve and spend any surplus before the next fight.")]);
    }
    if (!tips.length) tips.push([rows.length-1,"Review your worker count and income. Check whether saturated bases still have resources to mine."]);
    const initial = tips[0][0];
    tips.sort((a,b)=>a[0]-b[0]);
    windows.push({title,start,end,rate,pid,names:["You"],groups:[rows.map(s => [s.second*16,...metrics.map(k=>s[k])])],
      times,tips,initial,notes:[]});
  }
  return windows;
}

function chart({groups,times,end,start=0}, k) {
  const max = Math.ceil(Math.max(...groups.flat().map(row => row[k+1])) / 10) * 10 || 10;
  const y = value => 144 - value * 132 / max;
  const paths = groups.map((_,i) => i).reverse().map(g => {
    const points = groups[g].map((row,i) => (36 + (times[i]-start)*420/(end-start)) + "," + y(row[k+1])).join(" ");
    return `<polyline fill="none" stroke="${colors[g]}" stroke-width="3" stroke-dasharray="${["none","10 4","3 4"][g]}" points="${points}"/>`;
  });
  return `<div><strong>${labels[k]}</strong><svg viewBox="0 0 471 172" aria-hidden="true">
    ${[0,max/2,max].map(v => `<text x="4" y="${y(v)+4}">${v}</text><path stroke="#38526a" d="M36 ${y(v)}h420"/>`).join("")}
    ${[0,1,2,3,4,5].map(m => `<text text-anchor="middle" x="${36+m*84}" y="165">${clock(start+m*(end-start)/5).replace(/\.\d$/,"")}</text>`).join("")}
    ${paths.join("")}<line y1="6" y2="144" stroke="white" stroke-dasharray="3 3"/></svg></div>`;
}

export function mountOpening(host, report, subjects, analysis, player) {
  const data = openingModel(analysis, player, report, subjects);
  if (!data) {
    host.insertAdjacentHTML("beforeend", '<p class="notice">Opening unavailable. Check the player, replay clock and tracker samples.</p>');
    return;
  }
  renderWindow(host,data,player);
  const later = laterWindows(analysis,player,data.rate);
  for (const period of later) renderWindow(host,period,player);
  if (!later.length && analysis.replay.duration_seconds > 310) {
    host.insertAdjacentHTML("beforeend", '<p class="notice">No reliable later samples for this player.</p>');
  }
}

function renderWindow(host,data,player) {
  const {groups,times,end,names,start=0,title} = data;
  const heading = title ? title+" · "+clock(start).slice(0,-2)+"–"+clock(end).slice(0,-2) :
    end === 300 ? "First five minutes" : "Opening · " + clock(end);
  const panel = document.createElement("section");
  panel.className = "lc-opening";
  panel.innerHTML = `<div class="lc-top"><h2>${heading}</h2>
    ${names.map((n,i) => `<span style="color:${colors[i]}">${["━━","┅","⋯"][i]} ${n}</span>`).join("")}</div>
    <div class="lc-pair">${chart(data,0)}${chart(data,1)}</div>
    <label>Inspect sample　<output></output><input type="range" min="0" max="${times.length-1}" value="${data.initial}" aria-label="${title || "Opening"} sample"></label>
    <div class="lc-readout" aria-live="polite"></div>
    <small>${names.join(" / ")} · ${times.length} tracker samples. ${title ? "The chart tracks your replay. League medians apply only at the stated checkpoint." : names.includes("Gold") || names.includes("Platinum") ? "Historical local medians." : "No matched league benchmark."}</small>
    <div class="lc-plan"></div><div class="lc-pair lc-frames"></div>
    <small class="lc-camera"></small>`;
  host.append(panel);
  panel.querySelector("h2").append(" · " + player.race);
  const slider = panel.querySelector("input");
  function inspect() {
    const i = slider.valueAsNumber;
    const time = clock(times[i]);
    panel.querySelector("output").textContent = time;
    slider.setAttribute("aria-valuetext", time);
    for (const line of panel.querySelectorAll("line")) {
      line.setAttribute("x1",36+420*(times[i]-start)/(end-start));
      line.setAttribute("x2",36+420*(times[i]-start)/(end-start));
    }
    panel.querySelector(".lc-readout").innerHTML = labels.map((label,k) =>
      `<div>${label}<br>${groups.map((rows,g) => `<b style="color:${colors[g]}">${rows[i][k+1]}</b>`).join(" / ")}</div>`).join("");
  }
  slider.oninput = inspect;
  inspect();
  const plan = panel.querySelector(".lc-plan");
  if (data.plan) plan.textContent = data.plan;
  for (const [i,advice] of data.tips) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = clock(times[i]);
    button.dataset.sampleLoop = Math.round(times[i]*data.rate);
    button.onclick = () => {
      slider.value = i;
      inspect();
      slider.focus();
    };
    const tip = document.createElement("p");
    tip.append(button, "  " + advice);
    plan.append(tip);
  }
  panel.querySelector(".lc-camera").textContent = "Frame examples appear when a rendered clip matches a coaching moment or visible threat.";
  panel.dataset.pid = data.pid;
  panel.dataset.rate = data.rate;
  panel.dataset.end = end;
  panel.dataset.start = start;
  if (title) {
    panel.dataset.phase = title;
    panel.style.marginTop = "18px";
  }
  if (data.notes.length) panel.dataset.reviewed = "true";
  for (const note of data.notes) addCard(panel,note);
}

function addCard(panel,note) {
    panel.querySelector(".lc-camera").textContent = "Recorded camera · Threat markers and suggested routes, when available, are estimates.";

    const card = document.createElement("article");
    card.dataset.loop = note.loop;
    card.innerHTML = '<div hidden><img alt=""><svg viewBox="0 0 640 360" aria-hidden="true"><ellipse fill="none" stroke="#ffce68" stroke-width="4"/><path stroke="#65e5ff" stroke-width="7" fill="none"/></svg></div><strong></strong><p></p><button type="button" disabled>Clip unavailable</button>';
    const ellipse = card.querySelector("ellipse");
    if (note.circle) ["cx","cy","rx","ry"].forEach((k,i) => ellipse.setAttribute(k,note.circle[i]));
    card.querySelector("path").setAttribute("d",note.arrow);
    card.querySelector("strong").textContent = clock(note.loop/Number(panel.dataset.rate)) + " · " + note.title;
    card.querySelector("p").textContent = note.text;
    panel.querySelector(".lc-frames").append(card);
}

const normalized = n => Number.isFinite(n) && n >= 0 && n <= 1;

// Only recorded, team-visible cues can appear on a player-view thumbnail.
export function openingNote(clip,end,start=0) {
  const rate = clip.loops_per_second;
  const inside = loop => Number.isInteger(loop) && loop >= 0 && (!start || loop > start*rate) && loop <= end*rate && clip.loops.includes(loop);
  const visible = p => normalized(p?.x) && normalized(p?.y) && !p.hidden;
  const warning = clip.warnings?.find(w => inside(w?.loop) && w.loss_loop > w.loop &&
    ["Scout","Reposition","Retreat"].includes(w.action) && visible(w.frames?.[w.loop]));
  const loop = warning?.loop ?? clip.loops.find(t => inside(t) && clip.cues?.[t]?.hidden === false && visible(clip.cues[t]));
  if (loop == null) return null;
  const cue = warning ? warning.frames[loop] : clip.cues[loop];
  const escape = warning?.response?.escape;
  const route = escape?.fits && !escape.exposed && Array.isArray(escape.points) && escape.points.length >= 2 &&
    escape.points.every(p => Array.isArray(p) && p.length === 2 && p.every(normalized));
  return {loop, circle:[640*cue.x,360*cue.y,34,34],
    arrow:route ? "M"+escape.points.map(([x,y]) => [640*x,360*y].join(" ")).join(" L") : "",
    title:warning ? warning.action + " · " + ((warning.loss_loop-loop)/rate).toFixed(1) + "s before loss" : "Visible threat · " + (cue.unit || "Enemy"),
    text:route ? "Check the marked route toward safety before committing. Watch for other attackers." :
      warning ? "Check the circled threat. Could you pull exposed units toward support before the loss?" :
      cue.question || "Check the visible threat before moving forward."};
}

export function connectOpening(root, row, clip, pid) {
  for (const panel of root.querySelectorAll(".lc-opening")) connectWindow(panel,row,clip,pid);
}

function connectWindow(panel,row,clip,pid) {
  if (!panel || panel.dataset.pid !== String(pid) || Number(panel.dataset.rate) !== clip.loops_per_second ||
      (clip.player_id != null && String(clip.player_id) !== String(pid))) return;
  if (!panel.dataset.reviewed && panel.querySelectorAll("article").length < 3) {
    let note = openingNote(clip,Number(panel.dataset.end),Number(panel.dataset.start));
    if (!note) {
      const tip = [...panel.querySelectorAll("[data-sample-loop]")].find(el =>
        clip.loops.includes(Number(el.dataset.sampleLoop)));
      if (tip) note = {loop:Number(tip.dataset.sampleLoop), title:"Production check",
        text:tip.nextSibling.textContent.trim(), arrow:""};
    }
    if (note && !panel.querySelector('[data-loop="'+note.loop+'"]')) addCard(panel,note);
  }
  for (const card of panel.querySelectorAll(".lc-frames article")) {
    if (card.dataset.bound) continue;
    const index = clip.loops.indexOf(Number(card.dataset.loop));
    if (index < 0) continue;
    card.dataset.bound = "true";
    const image = card.querySelector("img");
    const button = card.querySelector("button");
    image.onload = () => {
      image.parentElement.hidden = false;
      button.disabled = false;
      button.textContent = "Review at " + clock(clip.loops[index]/clip.loops_per_second);
    };
    image.src = clip.base_url + String(index).padStart(6,"0") + ".jpg";
    button.onclick = () => {
      row.open = true;
      const slider = row.querySelector('input[type="range"]');
      slider.value = index;
      slider.dispatchEvent(new Event("input"));
      slider.focus({preventScroll:true});
      row.scrollIntoView({block:"center"});
    };
  }
}
