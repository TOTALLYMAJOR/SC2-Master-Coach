import { connectOpening } from "./opening.js";

const clock = (loop, rate) => {
  const seconds = Math.floor(loop / rate);
  return Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");
};

export function clipMarkup(moments, app) {
  if (!moments) return "";
  if (!moments.length) return '<p class="evidence-note">No flagged 3v3 window with reliable replay timing.</p>';
  return `<section class="panel" aria-labelledby="clipsTitle">
    <h2 id="clipsTitle">Replay clips</h2>
    <p>Local SC2 rendering follows your recorded camera center. The observer sees the same area without fog. Original HUD and zoom may differ.</p>
    <p class="evidence-note">Up to 15 seconds before and after each flagged window. Capture runs one clip at a time and saves frames locally. Review the context before calling a play a mistake.</p>
    ${moments.map(m => `<details class="replay-disclosure" data-clip>
      <summary><span><strong>${clock(m.event_start_loop,m.loops_per_second)} · ${app.safe(m.label)}</strong>
        <small role="status">Queued</small></span></summary>
      <div class="replay-disclosure-body"></div></details>`).join("")}
  </section>`;
}

function showSavings(summary, response) {
  const savings = response.savings;
  const heading = document.createElement("strong");
  heading.style.display = "block";
  heading.style.marginTop = "12px";
  heading.textContent = "Which losses might have been prevented?";
  summary.append(heading);
  for (const [key, label] of [["observed","Recorded losses"], ["escape","Pull back"],
                              ["own","Your support"], ["ally","Allied support"]]) {
    const estimate = savings[key];
    const units = Object.entries(estimate.units).map(([name,n]) => n + " × " + name);
    const row = document.createElement("div");
    const value = estimate.minerals + " minerals · " + estimate.gas + " gas"
      + (estimate.unknown ? " · Some costs unavailable" : "");
    const observed = key === "observed";
    const unavailable = !observed && key !== "escape" && !response[key];
    const outcome = unavailable ? "No supported estimate" : !units.length ? "No qualifying saves"
      : (observed ? "" : "Up to ") + units.join(", ") + " · " + value;
    row.textContent = label + " — " + outcome;
    summary.append(row);
  }
  const note = document.createElement("small");
  const count = Object.values(savings.observed.units).reduce((a,b) => a+b, 0);
  note.textContent = `Matched ${savings.matched} of ${count} losses to this frame. We count losses within 12 map units and 10 seconds of the first loss. Each option allows 0.5s to react. Support gets another 1s to intervene within 6 units. Compare replacement values separately. The same unit can appear in multiple options. Survival is uncertain.`;
  summary.append(note);
}

function showBattle(summary, {battle, unit, seconds}) {
  const heading = document.createElement("strong");
  heading.style.display = "block";
  heading.style.marginTop = "12px";
  heading.textContent = "Battle simulation · 6 seconds";
  summary.append(heading);
  if (battle.unavailable) {
    summary.append(document.createTextNode(battle.unavailable));
    return;
  }
  const intro = document.createElement("div");
  intro.textContent = `Recorded loss: ${unit} after ${seconds}s. Simulated from ${battle.participants} nearby units.`;
  summary.append(intro);
  const labels = {hold:"Hold", escape:"Pull back", focused:"Hold under focus fire",
    focusedEscape:"Pull back under focus fire", own:"Your support", ally:"Allied support"};
  for (const key of Object.keys(labels)) {
    const branch = battle.branches[key];
    if (!branch) continue;
    const row = document.createElement("div");
    const outcome = branch.death_time == null
      ? `${branch.hp} HP, ${branch.shield} shields`
      : `lost after ${branch.death_time}s`;
    row.textContent = `${labels[key]} — ${unit} ${outcome} · Your losses: ${branch.minerals} minerals, ${branch.gas} gas`;
    summary.append(row);
  }
  const caveat = document.createElement("small");
  caveat.textContent = "Enemies pursue their current target or the nearest legal target. Focus fire prioritizes the selected unit. " +
    (battle.landing ? "Flying Locusts attempt to land after 0.75s. " : "") +
    "Base attacks only. Support requires a modeled attack and arrival within six seconds. These scenarios omit new units, spells, projectile travel and traffic.";
  summary.append(caveat);
}

function showResponse(overlay, summary, response) {
  const {escape, seconds, unit} = response;
  const heading = document.createElement("strong");
  heading.textContent = unit + " · " + seconds + "s until recorded loss";
  summary.append(heading);
  function line(label, estimate, detail) {
    const row = document.createElement("div");
    const timing = !estimate ? "No supported estimate" :
      estimate.eta + "s · " + (estimate.fits ? "Within time" : "Beyond time") + " · " + detail;
    row.textContent = label + " — " + timing;
    summary.append(row);
  }
  line("Pull back", escape, escape?.distance + " map units" +
    (escape?.exposed ? " · Endpoint inside visible attack range" : ""));
  for (const [key, label] of [["own", "Your support"], ["ally", "Allied support"]]) {
    const option = response[key];
    line(label, option, option?.unit + " by " + option?.mode);
  }
  const limits = document.createElement("small");
  limits.textContent = "Travel at base speed from this frame. Pullback seeks four more map units of separation from visible enemies. Support must reach the starting position. Orders, traffic, enemy movement and firing time can change the outcome.";
  summary.append(limits);
  if (response.savings) showSavings(summary, response);
  if (response.battle) showBattle(summary, response);
  if (!escape?.points.every(p => p.every(n => Number.isFinite(n) && n >= 0 && n <= 1))) return;
  const path = document.createElementNS(overlay.namespaceURI, "polyline");
  path.setAttribute("points", escape.points.map(([x,y]) => [640*x,360*y].join(",")).join(" "));
  path.setAttribute("stroke", escape.fits ? "#79ffbf" : "#ffcf66");
  path.setAttribute("stroke-width", "5");
  path.setAttribute("stroke-linejoin", "round");
  if (!escape.fits) path.setAttribute("stroke-dasharray", "8 5");
  overlay.append(path);
  const end = document.createElementNS(overlay.namespaceURI, "circle");
  const [x,y] = escape.points.at(-1);
  end.setAttribute("cx", 640*x);
  end.setAttribute("cy", 360*y);
  end.setAttribute("r", "7");
  end.setAttribute("fill", path.getAttribute("stroke"));
  overlay.append(end);
}

function player(row, moment, clip) {
  const {loops, loops_per_second: rate} = clip;
  const body = row.querySelector(".replay-disclosure-body");
  const status = row.querySelector("small");
  status.textContent = `${clock(loops[0], rate)} – ${clock(loops.at(-1), rate)} · ${clip.fps} fps · Ready`;
  body.innerHTML = `<div style="display:grid;grid-template-columns:1fr 1fr;text-align:center"><strong>Your view</strong><strong>Observer view</strong></div>
    <div style="position:relative">
      <img width="1280" height="360" style="display:block;width:100%;height:auto" alt="Your replay view on the left, observer vision on the right">
      <svg viewBox="0 0 1280 360" aria-hidden="true" style="position:absolute;inset:0;width:100%;height:100%;pointer-events:none" fill="none"></svg>
    </div>
    <input type="range" style="width:100%" min="0" max="${loops.length-1}" value="0" aria-label="Replay frame">
    <div class="button-row"><button class="button primary">Play</button>
    <button class="button secondary" data-event-jump>Jump to event</button>
    <button class="button secondary" aria-pressed="true">Coaching markers <span aria-hidden="true">on</span></button><output></output></div>
    <div data-coaching style="min-height:4.5em;margin-top:12px">
      <strong></strong><div></div>
    </div>
    <div data-warnings hidden>
      <strong>Last marked chances before your first loss in this clip</strong>
      <div class="button-row" style="margin-block:8px"></div>
      <div data-response></div>
      <small>Estimates from nearby enemies visible to your team. Allow 6 seconds to scout, 3 to reposition or 1 to retreat. Combat may already have started. A safe route isn’t guaranteed.</small>
    </div>
    <p class="evidence-note"></p>`;
  const [play, jump, toggle] = body.querySelectorAll("button");
  const slider = body.querySelector("input");
  const image = body.querySelector("img");
  if (clip.observer_only) {
    body.firstElementChild.textContent = "Observer view / Recorded camera, fog removed";
    body.firstElementChild.style.display = "block";
    image.width = clip.width;
    image.alt = "Observer view following your camera with fog removed";
  }
  const note = body.querySelector("p");
  const overlay = body.querySelector("svg");
  const coaching = body.querySelector("[data-coaching]");
  const prompts = {
    Scout: "Could a scout check the approach before you commit?",
    Reposition: "Could you move toward support or bring defenders closer?",
    Retreat: "Which exposed units could you pull back now?"
  };
  const panel = body.querySelector("[data-warnings]");
  const summary = panel.querySelector("[data-response]");
  const warnings = (clip.warnings || []).filter(w => Object.hasOwn(prompts, w.action)
    && loops.includes(w.loop) && w.frames?.[w.loop] && w.loop < w.loss_loop);
  const lead = (w, loop) => ((w.loss_loop - loop) / rate).toFixed(1) + "s";
  for (const w of warnings) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "button secondary";
    button.textContent = w.action + " · " + lead(w, w.loop) + " before loss";
    button.onclick = () => { pause(); show(loops.indexOf(w.loop)); };
    panel.querySelector(".button-row").append(button);
  }
  panel.hidden = !warnings.length;
  toggle.hidden = coaching.hidden = !warnings.length && !Object.keys(clip.cues || {}).length;
  let enabled = !toggle.hidden;
  function annotate(i) {
    overlay.replaceChildren();
    summary.replaceChildren();
    const loop = loops[i];
    const warning = warnings.find(w => loop <= w.loop && w.frames[loop]);
    const cue = warning ? {...warning.frames[loop], hidden:false} : clip.cues?.[loop];
    const title = coaching.firstElementChild;
    const question = coaching.lastElementChild;
    title.textContent = question.textContent = "";
    if (!enabled || !image.complete || !image.naturalWidth) return;
    if (!cue || ![cue.x, cue.y].every(n => Number.isFinite(n) && n >= 0 && n <= 1)
        || typeof cue.hidden !== "boolean") {
      title.style.color = "";
      title.textContent = "No marked sighting in this frame";
      return;
    }
    const unit = String(cue.unit || "Enemy").replace(/([a-z])([A-Z])/g, "$1 $2")
      .replace(/^(.+) Burrowed$/, "Burrowed $1");
    const visibility = cue.hidden ? "Observer only" : "Visible to your team";
    const color = warning ? "#ffac86" : cue.hidden ? "#ffcf66" : "#65f3ff";
    title.style.color = color;
    title.textContent = `${visibility} · ${unit}${cue.moving ? " moving" : ""} · Approximate area`;
    if (warning) {
      title.textContent = warning.action + " · " + lead(warning, loop) + " before loss · Visible threat area";
      question.textContent = prompts[warning.action];
      if (loop === warning.loop && warning.response) showResponse(overlay, summary, warning.response);
    } else {
      question.textContent = cue.question;
    }
    for (const offset of cue.hidden ? [640] : [0, 640]) {
      const ring = document.createElementNS(overlay.namespaceURI, "circle");
      ring.setAttribute("cx", offset + 640 * cue.x);
      ring.setAttribute("cy", 360 * cue.y);
      ring.setAttribute("r", 30);
      ring.setAttribute("stroke", color);
      ring.setAttribute("stroke-width", 4);
      if (warning) ring.setAttribute("stroke-dasharray", "17 6");
      ring.style.filter = "drop-shadow(0 1px 2px black)";
      overlay.append(ring);
    }
  }
  toggle.onclick = () => {
    enabled = !enabled;
    toggle.setAttribute("aria-pressed", String(enabled));
    toggle.querySelector("span").textContent = enabled ? "on" : "off";
    coaching.hidden = !enabled;
    panel.hidden = !enabled || !warnings.length;
    annotate(slider.valueAsNumber);
  };
  if (clip.start_trimmed || clip.end_trimmed) note.textContent = "Clip shortened to the available recorded camera and replay.";
  let timer, playing = false;
  function pause() {
    clearTimeout(timer);
    playing = false;
    play.textContent = "Play";
  }
  function show(i) {
    clearTimeout(timer);
    const loop = loops[i];
    const phase = loop < moment.event_start_loop ? "Before" : loop > moment.event_end_loop ? "After" : "During";
    const label = clock(loop, rate) + " · " + phase;
    slider.value = i;
    slider.setAttribute("aria-valuetext", label);
    body.querySelector("output").textContent = label;
    image.src = clip.base_url + String(i).padStart(6,"0") + ".jpg";
    overlay.replaceChildren();
    summary.replaceChildren();
    coaching.style.visibility = "hidden";
  }
  image.onerror = () => {
    pause();
    status.textContent = "Frame unavailable";
    note.textContent = "Local frame missing. Reopen the report to check the clip.";
  };
  image.onload = () => {
    const i = slider.valueAsNumber;
    annotate(i);
    coaching.style.visibility = "visible";
    if (!playing || !row.isConnected || !row.open || i === loops.length-1) return pause();
    timer = setTimeout(() => show(i+1), 1000 * (loops[i+1] - loops[i]) / rate);
  };
  play.onclick = () => {
    if (playing) return pause();
    playing = true;
    play.textContent = "Pause";
    show(slider.valueAsNumber === loops.length-1 ? 0 : slider.valueAsNumber);
  };
  slider.oninput = () => { pause(); show(slider.valueAsNumber); };
  jump.onclick = () => { pause(); show(Math.max(0, loops.findIndex(loop => loop >= moment.event_start_loop))); };
  row.ontoggle = () => { if (!row.open) pause(); };
  if (row.dataset.pendingJump && row.open) jump.click();
  else show(0);
  if (row.dataset.pendingLead && row.open) play.click();
  delete row.dataset.pendingLead;
  delete row.dataset.pendingJump;
}

export async function captureClips(root, app, caseId, pid, moments) {
  const rows = root.querySelectorAll("[data-clip]");
  const priority = i => Number(moments[i].label.includes("sustained gap"));
  for (const [index,row] of [...rows.entries()].sort(([a],[b]) => priority(b)-priority(a))) {
    if (!row.isConnected) break;
    const moment = moments[index];
    const status = row.querySelector("small");
    const links = root.querySelectorAll('.lc-gaps [data-watch="' + index + '"]');
    const notice = text => {
      for (const link of links) link.nextElementSibling.textContent = text;
    };
    status.textContent = "Rendering locally…";
    notice("Rendering locally. Replay samples are available now.");
    try {
      const clip = await app.api.captureClip(caseId, pid, moment.key);
      if (links.length && (!clip.actual_game_render || String(clip.player_id) !== String(pid)
          || clip.loops_per_second !== moment.loops_per_second || !Array.isArray(clip.loops)
          || clip.loops.length < 2 || clip.loops[0] > moment.event_start_loop || clip.loops.at(-1) < moment.event_end_loop
          || !clip.loops.every((v,i,a) => Number.isInteger(v) && v >= moment.start_loop &&
            v <= moment.end_loop && (!i || v > a[i-1]))
          || clip.base_url !== "/api/cases/" + caseId + "/frames/clip-" + moment.key + "/")) {
        throw new Error("Clip identity or timing mismatch.");
      }
      if (row.isConnected) {
        player(row, moment, clip);
        notice(clip.observer_only ? "Ready / Observer view at your camera position, fog removed." : "Ready / Your camera on the left, observer on the right.");
        if (!clip.observer_only) connectOpening(root, row, clip, pid);
      }
    } catch (error) {
      status.textContent = "Capture unavailable";
      notice("Video unavailable. Inspect the replay samples above.");
      for (const link of links) link.hidden = true;
      row.querySelector(".replay-disclosure-body").textContent = error.message;
      if (error.status === 409) break;
    }
  }
}
