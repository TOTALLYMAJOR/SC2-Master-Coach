import { render as report } from "./replay.js";
import { lessonPlan, validClip, validMatch, clock, reading, sampleAt, frameCue, markerAt, coachLesson, fieldAdvice, lessonReminder } from "../lesson.js";

const lastKey = "sc2-master-coach:video-case:v1";

export async function render({root, route, app}) {
  const token = app.state.routeToken;
  let id = route.params[0];
  if (!id) {
    try { id = localStorage.getItem(lastKey); } catch {}
    if (!id) {
      await app.refreshSummary(["recent"]);
      if (token !== app.state.routeToken) return;
      id = app.state.recent.find(row => row.source_evidence_class === "observed_replay")?.case_id;
    }
  }
  if (!id) {
    root.innerHTML = '<section class="panel"><h1>Video lessons</h1><p>Import a replay and choose your player to review a short moment.</p><button class="button primary">Import replay</button></section>';
    root.querySelector("button").onclick = app.chooseReplay;
    return;
  }
  // Reuse the report's selection, case integrity, follow-up and practice logic.
  await report({root, route:{...route, params:[id]}, app, lesson:mount});
}

const paths = {pause:'M6 4H10V20H6Z M14 4H18V20H14Z', economy:'M12 1 17 4 17 10 12 13 7 10 7 4Z M7 10 2 13 2 19 7 22 12 19 12 13 M17 10 22 13 22 19 17 22 12 19',eye:'M1 12Q12 -3 23 12Q12 27 1 12Z M16 12a4 4 0 1 1-8 0a4 4 0 1 1 8 0',shield:'M12 2q4 3 9 3v6q0 6-9 11-9-5-9-11V5q5 0 9-3Z',down:'M6 9 12 15 18 9',play:'M6 4 20 12 6 20Z',full:'M3 9V3H9M15 3H21V9M3 15V21H9M15 21H21V15',mark:'M5 21V4Q5 2 7 2H17Q19 2 19 4V21L12 16Z',cycle:'M20 10a8 8 0 0 0-14-4l-3 3V3m0 6H9M4 14a8 8 0 0 0 14 4l3-3v6m0-6h-6',workers:'M12 2 22 8 12 14 2 8Z M3 13 12 18 21 13M3 17 12 22 21 17',gem:'M2 9 7 3H17L22 9 12 21Z M2 9H22M12 21 8 9 12 3 16 9Z',pointer:'M12 2V6 M12 18V22M2 12H6M18 12H22M20 12a8 8 0 1 1-16 0a8 8 0 0 1 16 0 M14 12a2 2 0 1 1-4 0a2 2 0 0 1 4 0',settings:'M3 7H6M10 7H21M3 17H14M18 17H21 M6 7a2 2 0 1 0 4 0a2 2 0 0 0-4 0M14 17a2 2 0 1 0 4 0a2 2 0 0 0-4 0'};
function icon(key, size=19) {
  const fill = ["play","pause","mark"].includes(key) ? "currentColor" : "none";
  return `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24"
    fill="${fill}" stroke="currentColor" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.8"><path d="${paths[key]}"/></svg>`;
}
const lenses = {
  economy:["Economy","economy","Income · Supply · Timing"],
  attention:["Attention","eye","Camera · Vision · Cues"],
  positioning:["Positioning","shield","Space · Angles · Risk"]
};
const thumb = (observer=false) => `<span class="vl-thumb${observer ? " observer" : ""}"><img alt="" hidden><span data-stamp></span></span>`;

function layout(plan, analysis, link, choices, canSave, esc) {
  const {caseId,pid,map,matchup,matchApm} = plan;
  const score = matchApm === null ? "—" : matchApm;
  const apmTitle = matchApm === null ? "Actions per minute unavailable in this replay"
    : "Actions per minute • SC2 match average for the selected player";
  return `<section class="vl" data-video-case="${esc(caseId)}" data-video-player="${esc(pid)}">
    <div class="vl-intro">
      <div class="vl-identity">
        <div class="vl-label">Replay analysis · Coach lens</div>
        <h1 title="${esc(map)}">${esc(map)} <span>${esc(matchup || "")}</span></h1>
        <div class="vl-meta">
          <select aria-label="Review player" data-player>${choices}</select>
          ${plan.match ? `<button data-match title="Prepare both views on D: at 8 fps, then play from the first recorded camera.">Full match · ${esc(analysis.replay.duration)}</button>` :
            analysis.replay?.duration ? `<span>${esc(analysis.replay.duration)} game</span>` : ""}
          <a href="${esc(link)}">Full report</a><button data-import>Import replay</button>
        </div>
      </div>
      <div class="vl-lenses" role="group" aria-label="Coach lens">
        ${Object.entries(lenses).map(([id,[name,key,desc]]) => `
          <button data-lens="${id}" aria-pressed="false">${icon(key,36)}
            <span><b>${name}</b><small>${desc}</small></span></button>`).join("")}
      </div>
    </div>
    <div class="vl-content">
      <div class="vl-left">
        <div class="vl-player" tabindex="0" role="group" aria-label="Replay. Space plays or pauses, arrow keys change frames.">
          <div class="vl-stage">
            <div class="vl-media" hidden><img alt="Rendered replay frame"></div>
            <div class="vl-graph">
              <div data-measures>${["Supply", "Workers", "Minerals"].map(name => `<div>${name}<strong>—</strong></div>`).join("")}</div>
              <svg viewBox="0 0 840 128" preserveAspectRatio="none" aria-label="Recorded supply used and available capacity" role="img">
                <path stroke="#385165" d="M0 118H840 M0 70H840 M0 22H840"/>
                <path data-cap stroke="#ffcf71" stroke-dasharray="7 6"/>
                <path data-used stroke="#68e7ff"/>
                <path data-cursor stroke="#fff" d="M0 4V125"/>
              </svg>
              <div class="vl-legend"><span>Supply used</span><span>Capacity</span><span data-sample></span></div>
            </div>
            <div class="vl-strip">
              <div class="vl-kind"><b data-kind>Replay data</b><small data-time></small></div>
              <button hidden data-view>${icon("eye")}<span>Observer view</span></button>
              <button data-suggest aria-pressed="true">${icon("settings")}<span>Coach marks</span></button>
            </div>
            <div class="vl-marks" hidden>
              <div data-annotation></div>
              <div data-tip></div>
            </div>
            <div class="vl-stats">
              <span data-workers>${icon("workers")}<b></b></span>
              <span data-minerals>${icon("gem")}<b></b></span>
              <span data-apm title="${apmTitle}" aria-label="${apmTitle} · ${score}">${icon("pointer")}<b>${score} APM</b> · match avg</span>
            </div>
          </div>
          <div class="vl-controls">
            <button data-play aria-label="Play" title="Play">${icon("play",22)}</button>
            <div class="vl-time"><strong data-clock></strong> / <span data-end></span></div>
            <div class="vl-track">
              <input type="range" min="0" step="1" value="0" aria-label="Replay position">
              <div class="vl-jumps" aria-label="Lesson moments"></div>
            </div>
            <button data-speed aria-label="Half speed" title="Toggle half speed" aria-pressed="false">1×</button>
            <button data-full aria-label="Full screen" title="Full screen">${icon("full",21)}</button>
          </div>
          <div class="vl-status"><span role="status">Preparing local footage. Replay data is ready to play.</span><button hidden data-retry>Retry footage</button></div>
        </div>
        <div class="vl-compare">
          <div class="vl-label">Frame comparison <span data-same></span></div>
          <div class="vl-cards">
            <button data-side="player">${thumb()}<span><b>Player camera</b><span data-vision></span></span></button>
            <strong>VS</strong>
            <button data-side="observer">${thumb(true)}<span><b>Observer view</b><span data-vision></span></span></button>
          </div>
          <div data-wait>Frame comparison needs both captured views. Explore the recorded supply timeline while you wait.</div>
        </div>
      </div>
      <aside class="vl-right" aria-label="Coaching lesson">
        <div class="vl-notes">
          <div class="vl-heading">
            <div class="vl-headline"><span class="vl-label" data-kind-lens></span><span data-advice-time></span></div>
            <h2 aria-live="polite"></h2>
            <div class="vl-advice">
              <b>Survive</b><span data-survive></span>
              <b>At main</b><span data-build></span>
            </div>
          </div>
          ${["Evidence","Meaning","Next time"].map((name,i) => `
          <button class="vl-step">
            <span class="vl-bar"><span class="vl-label"><b>${i+1}</b>${name}</span><strong></strong></span>
            <span class="vl-row">${thumb()}<span><span data-step-copy></span>
              <small>${["Replay evidence · Observed","Interpretation · Possible","Practice · Suggested"][i]}</small>
            </span></span>
          </button>`).join("")}
        </div>
        ${canSave ? `<button class="vl-action" data-drill>${icon("mark",25)}<span>
          <b>Save as today’s focus</b><small>Build reminder · ${clock(plan.focus,plan.rate)} · ${esc(plan.title)}</small></span></button>` :
          `<a class="vl-action" href="${esc(link)}">${icon("pointer",25)}<span><b>Review full report</b>
          <small>No confirmed practice target for this moment</small></span></a>`}
        <button class="vl-action" data-cycle>${icon("cycle",25)}<span><b>Try another lens</b><small></small></span></button>
      </aside>
    </div>
  </section>`;
}

// Keep callouts inside the image. The ring shows a projected area, not a unit hitbox.
function drawCue(cue, esc) {
  // The projected ground point is below a lifted Terran building. Outline
  // the area above its shadow, allowing for height and camera perspective.
  const lifted = cue.unit.endsWith(" in flight");
  const radius = lifted ? 63 : 36;
  const x = cue.x*640, y = Math.max(0,cue.y*360 - (lifted ? 62 : 0));
  const dir = x < 320 ? 1 : -1;
  const label = Math.max(10,Math.min(450,x + (dir === 1 ? radius+44 : -radius-224)));
  const top = Math.max(64,Math.min(245,y > 160 ? y-98 : y+46));
  const target = dir === 1 ? label : label+180;
  const color = cue.hidden ? "#ce94ff" : "#45e9ff";
  return `<svg class="vl-cue" aria-hidden="true" viewBox="0 0 640 360">
    <g stroke="${color}" stroke-width="1.5">
      <circle cx="${x}" cy="${y}" r="${radius}" stroke-dasharray="6 4" fill="${color}" fill-opacity=".08"/>
      <path d="M${x+dir*radius} ${y} L${target} ${top+20}" fill="none"/>
      <circle cx="${x+dir*radius}" cy="${y}" r="2.5" fill="${color}"/>
      <rect x="${label}" y="${top}" width="180" height="41" rx="4" fill="#060e1a" fill-opacity=".95"/>
    </g>
    <text x="${label+10}" y="${top+16}" font-size="9" font-weight="700" letter-spacing=".7" fill="${color}">${cue.hidden ? "HIDDEN BY FOG" : "IN PLAYER VISION"}${cue.moving ? " · MOVING" : ""}</text>
    <text x="${label+10}" y="${top+31}" font-size="10" fill="white">${esc(cue.unit.slice(0,30))}</text>
  </svg>`;
}

function supplyMark(sample, rate) {
  const used = sample?.food_used, cap = sample?.food_made;
  if (!Number.isFinite(used) || !Number.isFinite(cap) || cap <= 0 || used < 0) return "";
  const pct = Math.min(100,100*used/cap);
  return `<div class="vl-supply"><b>${icon("economy")}${used >= cap ? "Supply limit" : "Supply"}</b>
    <strong>${used} / ${cap} <small>used</small></strong>
    <span style="--used:${pct}%;--units:${Math.min(cap,20)}"></span>
    <small>${clock(sample.second*16,rate)} · Replay sample</small></div>`;
}

function mount(context) {
  const {root, app, caseId, analysis, drill, selectedPid} = context;
  const plan = lessonPlan(context);
  const link = app.routePath("replay", caseId);
  const esc = app.safe;
  const isCurrent = () => root.contains(panel) && token === app.state.routeToken;
  const token = app.state.routeToken;
  try { localStorage.setItem(lastKey,caseId); } catch {}
  if (!plan) {
    root.innerHTML = `<section class="panel"><h1>Video unavailable for this player</h1>
      <p>This replay has no matching timed evidence for a clip. You can still inspect its report.</p>
      <a class="button primary" href="${link}">Open report</a> <button class="button secondary">Import another replay</button></section>`;
    root.querySelector("button").onclick = app.chooseReplay;
    return;
  }
  const {pid,series,moment,focus,rate} = plan;
  const choices = analysis.players.map(row =>
    `<option value="${esc(String(row.pid))}" ${String(row.pid) === pid ? "selected" : ""}>${esc(row.name || row.display_name || "Player "+row.pid)}</option>`).join("");
  const canSave = plan.supported && drill && String(drill.playerPid) === pid && drill.sourceCaseId === caseId;
  root.innerHTML = layout(plan,analysis,link,choices,canSave,esc);
  const panel = root.querySelector(".vl");
  const el = selector => panel.querySelector(selector);
  const all = selector => panel.querySelectorAll(selector);
  const slider = el(".vl-track input");
  const play = el("[data-play]");
  const media = el(".vl-media");
  const view = el("[data-view]");
  const status = el('[role="status"]');
  const retry = el("[data-retry]");
  const img = el(".vl-media img");
  const marks = el(".vl-marks");
  const matchButton = el("[data-match]");
  let shortClip, matchClip, preparing = false;
  let lens = "economy", showMarks = true;
  const timeAt = loop => clock(loop,rate);
  const src = i => clip.base_url + String(i).padStart(6,"0") + ".jpg";
  function updateView() {
    media.classList.toggle("observer",observer);
    el("[data-kind]").textContent = !clip ? "Replay data · reconstruction" : observer ? "Observer · Fog removed" : "Player camera";
    view.querySelector("span").textContent = observer ? "Player view" : "Observer view";
    img.alt = observer ? "Observer frame with fog removed" : "Player camera frame";
    for (const button of all("[data-side]")) {
      button.setAttribute("aria-pressed",String((button.dataset.side === "observer") === observer));
    }
  }
  function annotate(n) {
    const sample = sampleAt(plan.samples,n);
    const advice = fieldAdvice(plan,clip,n);
    el("[data-advice-time]").textContent = "Suggestions · " + timeAt(n);
    el("[data-survive]").textContent = advice.survive;
    el("[data-build]").textContent = advice.build;
    const [,workers,minerals] = reading(sample);
    const stamp = sample ? "Last sample at " + timeAt(sample.second*16) : "No recent sample";
    for (const [key,value] of [["workers",workers],["minerals",minerals]]) {
      const node = el("[data-"+key+"]");
      node.title = stamp;
      node.querySelector("b").textContent = value + " " + key;
    }
    marks.hidden = !clip || !showMarks;
    if (marks.hidden) return;
    const cue = markerAt(clip,n,observer);
    const annotation = el("[data-annotation]");
    const tip = el("[data-tip]");
    if (lens === "economy") {
      annotation.innerHTML = supplyMark(sample,rate);
      tip.textContent = annotation.childElementCount ? "" : "No recent supply sample";
    } else {
      annotation.innerHTML = cue ? drawCue(cue,esc) : "";
      tip.textContent = cue ? "" : (lens === "attention" ? "Check what the fog hides" : "Trace an approach to your base");
    }
  }
  function compare(n) {
    if (!clip) return;
    const cue = frameCue(clip,n);
    el("[data-same]").textContent = "Same moment · " + timeAt(n);
    const descriptions = cue?.hidden ? ["Fog hides this unit from your side.",cue.unit + " appears with fog lifted."] :
      cue ? [cue.unit + " is visible to your side.","Compare the surrounding area with fog lifted."] :
        ["What your side could see at this moment.","Same camera, fog lifted. Look for any difference."];
    all("[data-side]").forEach((button,i) => {
      const picture = button.querySelector("img");
      if (picture.src !== img.src) picture.src = img.src;
      picture.hidden = false;
      button.querySelector("[data-stamp]").textContent = timeAt(n);
      button.querySelector("[data-vision]").textContent = descriptions[i];
    });
  }
  function selectLens(id) {
    lens = id;
    const chapter = matchClip && clip === matchClip ? {...clip,loops:clip.loops.filter(n =>
      n >= moment.start_loop && n <= moment.end_loop)} : clip;
    const lesson = coachLesson(plan,chapter?.loops.length ? chapter : null,lens);
    const [name,key] = lenses[lens];
    all("[data-lens]").forEach(b => b.setAttribute("aria-pressed",String(b.dataset.lens === lens)));
    el("[data-kind-lens]").innerHTML = icon(key,16) + name + " lens";
    el(".vl-heading h2").textContent = lesson.title;
    if (canSave) el("[data-drill] b").textContent = id === "economy" ? "Save as today’s focus" : "Save economy focus";
    el(".vl-heading h2").title = lesson.intro;
    const other = Object.keys(lenses).filter(k => k !== lens).map(k => lenses[k][0]);
    el("[data-cycle] small").textContent = "Explore " + other.join(" or ");
    all(".vl-step").forEach((button,i) => {
      const step = lesson.steps[i];
      const atOrAfter = loops.findIndex(n => n >= step.loop);
      const frame = atOrAfter === -1 ? loops.length-1 : atOrAfter;
      button.querySelector("strong").textContent = timeAt(loops[frame]);
      button.querySelector("[data-step-copy]").textContent = step.text;
      const picture = button.querySelector("img");
      picture.parentNode.classList.toggle("observer",step.observer);
      picture.parentNode.hidden = !clip;
      if (clip) {
        picture.onerror = () => { picture.hidden = true; };
        picture.hidden = false;
        picture.src = src(frame);
      }
      button.onclick = () => {
        observer = !!clip && step.observer;
        updateView();
        jump(frame);
      };
    });
    annotate(loops[index]);
  }
  const px = loop => Math.max(0, 840 * (loop - moment.start_loop) / (moment.end_loop - moment.start_loop));
  const max = Math.max(1,...series.flatMap(row => [row.food_used,row.food_made]).filter(Number.isFinite));
  for (const [attr,key] of [["cap","food_made"],["used","food_used"]]) {
    let path = "";
    for (const row of series) {
      if (!Number.isFinite(row[key])) continue;
      const x = px(row.second * 16);
      const y = 118 - 105 * row[key] / max;
      path += path ? `H${x} V${y}` : `M${x} ${y}`;
    }
    if (path) el("[data-"+attr+"]").setAttribute("d", path+"H840");
  }

  let loops = plan.loops, clip = null, index = 0, playing = false, slow = false, timer, observer = false;
  const near = target => loops.reduce((best,n,i) => Math.abs(n-target)<Math.abs(loops[best]-target)?i:best,0);
  function pause() {
    clearTimeout(timer);
    playing = false;
    play.innerHTML = icon("play",22);
    play.setAttribute("aria-label",play.title = "Play");
  }
  function schedule() {
    clearTimeout(timer);
    if (!isCurrent() || index >= loops.length-1) return pause();
    if (playing) timer = setTimeout(() => show(index+1), (loops[index+1]-loops[index]) * (slow?2000:1000) / rate);
  }
  function show(i) {
    if (!isCurrent()) return pause();
    index = Math.max(0,Math.min(loops.length-1,i));
    const n = loops[index];
    const time = clock(n,rate);
    slider.value = index;
    slider.setAttribute("aria-valuetext",time);
    el("[data-clock]").textContent = time;
    slider.style.setProperty("--progress",(100*index/(loops.length-1))+"%");
    el("[data-time]").textContent = time + (clip && clip === matchClip ? " · Full match" : " · Lesson");
    annotate(n);
    if (clip) {
      img.src = src(index);
      compare(n);
    } else {
      const sample = sampleAt(series,n);
      const values = reading(sample);
      panel.querySelectorAll("[data-measures] strong").forEach((node,j) => node.textContent = values[j]);
      el("[data-sample]").textContent = sample ? "Sample at " + clock(sample.second*16,rate) : "No recent sample";
      el("[data-cursor]").setAttribute("transform","translate("+px(n)+" 0)");
      schedule();
    }
  }
  function jump(i) { pause(); show(i); }
  function timeline() {
    slider.max = loops.length-1;
    el("[data-end]").textContent = timeAt(loops.at(-1));
    el(".vl-cards").hidden = !clip;
    el("[data-wait]").hidden = !!clip;
    el("[data-same]").textContent = "";
    panel.classList.toggle("vl-data",!clip);
    el("[data-suggest]").hidden = !clip;
    updateView();
    selectLens(lens);
    const whole = clip && clip === matchClip;
    if (matchButton) {
      matchButton.textContent = whole ? "Back to lesson · "+timeAt(focus) : "Full match · "+analysis.replay.duration;
      matchButton.title = whole ? "Jump back to the short lesson" : "Watch from the first recorded camera. Prepares locally on D: at 8 fps.";
    }
    const markers = whole ? [[near(focus),moment.label]] :
      [[0,"Before"],[near(focus),moment.label],[loops.length-1,"After"]];
    const row = el(".vl-jumps");
    row.replaceChildren();
    for (const [i,name] of markers) {
      const button = document.createElement("button");
      button.setAttribute("aria-label",button.title = name + " · " + timeAt(loops[i]));
      button.style.left = 100*i/(loops.length-1) + "%";
      button.onclick = () => jump(i);
      row.append(button);
    }
  }
  function fallback(message) {
    const at = loops[index];
    pause();
    clip = null;
    loops = plan.loops;
    media.hidden = view.hidden = true;
    el(".vl-graph").hidden = false;
    observer = false;
    status.textContent = message;
    retry.hidden = false;
    timeline();
    show(near(at));
  }
  function openVideo(result, at) {
    pause();
    clip = result;
    loops = result.loops;
    index = near(at);
    observer = false;
    media.hidden = view.hidden = false;
    el(".vl-graph").hidden = retry.hidden = true;
    status.textContent = "";
    timeline();
    show(index);
  }
  function returnToLesson(message="") {
    if (shortClip) openVideo(shortClip,focus);
    else fallback(message || "Retry footage to prepare the lesson.");
    if (message) status.textContent = message;
  }
  if (matchButton) matchButton.onclick = async () => {
    if (preparing) return;
    if (clip && clip === matchClip) return returnToLesson();
    pause();
    retry.hidden = true;
    preparing = matchButton.disabled = true;
    status.textContent = "Checking D: · First capture can take several minutes. Keep Coach open.";
    let poll;
    async function update() {
      if (!isCurrent() || !preparing) return;
      try {
        const {phase,completed,total} = await app.api.matchProgress(caseId,plan.match.key);
        if (!preparing || !isCurrent()) return;
        if (total) {
          const second = phase === "observer";
          status.textContent = "Preparing on D: · "+(second ? "Observer" : "Player")+" view · "+
            Math.floor(50*((second ? 1 : 0)+completed/total))+"% · Keep Coach open";
        }
      } catch { /* The capture request reports the final result. */ }
      if (preparing) poll = setTimeout(update,1500);
    }
    try {
      if (!matchClip) {
        poll = setTimeout(update,1000);
        const result = await app.api.fullMatch(caseId,pid,plan.match.key);
        if (!isCurrent()) return;
        if (!validMatch(plan,result)) throw Error("The two views did not cover the same full match.");
        matchClip = result;
      }
      openVideo(matchClip,0);
      if (!document.hidden) play.click();
    } catch (error) {
      if (isCurrent()) {
        retry.hidden = !!shortClip;
        status.textContent = error.message || "Reconnect D: and try Full match again.";
        if (error.body?.code === "render_paused") {
          if (error.body.resumable) {
            matchButton.textContent = "Resume match";
            matchButton.title = "Continue preparing both views from the saved frames";
            status.textContent += " Keep Coach open to save progress. Select Resume match when ready.";
          } else {
            status.textContent += " Select Full match when ready.";
          }
        }
      }
    } finally {
      clearTimeout(poll);
      preparing = matchButton.disabled = false;
    }
  };
  async function capture() {
    if (matchButton) matchButton.disabled = true;
    retry.hidden = true;
    status.textContent = "Rendering locally. Replay data is ready to play.";
    try {
      const result = await app.api.captureClip(caseId,pid,moment.key);
      if (!isCurrent()) return;
      if (!validClip(plan,result)) return fallback("The footage does not match this replay, player or time.");
      shortClip = result;
      openVideo(result,loops[index]);
    } catch (error) {
      if (!isCurrent()) return;
      if (["game_open","render_paused"].includes(error.body?.code)) {
        status.textContent = error.message;
        retry.hidden = false;
      } else {
        fallback(error.status === 503 || error.status === 409 ? error.message :
          "Local footage unavailable. Check the SC2 installation, replay version and map.");
      }
    } finally {
      if (matchButton) matchButton.disabled = false;
    }
  }
  img.onload = schedule;
  img.onerror = () => {
    if (!clip || !isCurrent()) return;
    if (clip === matchClip) {
      matchClip = null;
      return returnToLesson("Match frame unavailable. Check D: and select Full match again.");
    }
    shortClip = null;
    fallback("A captured frame is missing. Reopen the report to check the clip.");
  };
  play.onclick = () => {
    if (playing) return pause();
    playing = true;
    play.innerHTML = icon("pause",22);
    play.setAttribute("aria-label",play.title = "Pause");
    if (index === loops.length-1) show(0);
    else if (!clip || img.complete) schedule();
  };
  slider.oninput = () => jump(slider.valueAsNumber);
  el("[data-speed]").onclick = event => {
    slow = !slow;
    event.currentTarget.setAttribute("aria-pressed",String(slow));
    event.currentTarget.textContent = slow ? "½×" : "1×";
    if (playing && (!clip || img.complete)) schedule();
  };
  const player = el(".vl-player");
  const full = el("[data-full]");
  full.hidden = !document.fullscreenEnabled;
  full.onclick = async () => {
    try {
      if (document.fullscreenElement === player) await document.exitFullscreen();
      else await player.requestFullscreen();
    } catch {
      status.textContent = "Full screen is unavailable in this window.";
    }
  };
  player.onfullscreenchange = () => {
    full.setAttribute("aria-label",full.title = document.fullscreenElement === player ? "Exit full screen" : "Full screen");
  };
  function switchView(useObserver) {
    if (!clip) return;
    observer = useObserver;
    updateView();
    annotate(loops[index]);
  }
  view.onclick = () => switchView(!observer);
  all("[data-side]").forEach(button => button.onclick = () => switchView(button.dataset.side === "observer"));
  all("[data-lens]").forEach(button => button.onclick = () => selectLens(button.dataset.lens));
  el("[data-cycle]").onclick = () => {
    const keys = Object.keys(lenses);
    selectLens(keys[(keys.indexOf(lens)+1)%keys.length]);
  };
  el("[data-suggest]").onclick = event => {
    showMarks = !showMarks;
    event.currentTarget.setAttribute("aria-pressed",String(showMarks));
    annotate(loops[index]);
  };
  panel.onkeydown = event => {
    if (event.target.closest("select,input,button,a") || event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.code === "Space") play.click();
    else if (event.key === "ArrowLeft") jump(index-1);
    else if (event.key === "ArrowRight") jump(index+1);
    else return;
    event.preventDefault();
  };
  el("[data-import]").onclick = app.chooseReplay;
  retry.onclick = () => capture();
  el("[data-player]").onchange = async event => {
    const picker = event.currentTarget;
    picker.disabled = true;
    pause();
    try {
      await app.setReplayPlayer(caseId,picker.value);
      if (isCurrent()) app.navigate("video",caseId);
    } catch {
      picker.value = pid;
      picker.disabled = false;
      status.textContent = "Could not confirm the new player. Reopen the report.";
    }
  };
  if (canSave) el("[data-drill]").onclick = async event => {
    const button = event.currentTarget;
    button.disabled = true;
    pause();
    try {
      const data = await app.api.caseDetail(caseId);
      if (!isCurrent()) return;
      if (String(data.selected_player_pid) !== pid || data.manifest.digest_sha256 !== plan.digest
          || data.learning.lesson_moment?.key !== moment.key) throw Error("The selection changed. Reopen this lesson.");
      app.setActiveDrill({...drill,lessonReminder:lessonReminder(plan)});
      app.navigate("practice");
    } catch(error) {
      button.disabled = false;
      status.textContent = error.message || "The practice target could not be saved.";
    }
  };
  timeline();
  show(near(focus));
  void capture();
}
