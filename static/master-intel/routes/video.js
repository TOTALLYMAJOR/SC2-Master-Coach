import { bindActivity } from "../activity.js";
import { render as report } from "./replay.js";
import { lessonPlan, validClip, validMatch, clock, reading, sampleAt, dataTrack, frameCue, markerAt, coachLesson, matchHighlights, fieldAdvice, lessonReminder } from "../lesson.js";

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
    root.innerHTML = '<section class="panel"><h1>Video lessons</h1><p>Import a replay and choose your player to review a short moment.</p><button class="button primary">Import replay</button> <a class="button secondary" href="#/home?library=video">My replays</a></section>';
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

function layout(plan, analysis, link, choices, canSave, esc, focusCheck) {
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
          <a href="${esc(link)}">Full report</a><a href="#/home?library=video">My replays</a><button data-import>Import replay</button>
          ${focusCheck ? `<a href="#/practice?replay=${encodeURIComponent(caseId)}">${focusCheck.status === "withheld" ? "Why this game differs" : "Check saved focus"}</a>` : ""}
        </div>
      </div>
      <div class="vl-lenses" role="group" aria-label="Coach lens">
        ${Object.entries(lenses).map(([id,[name,key,desc]]) => `
          <button data-lens="${id}" aria-pressed="false">${icon(key,36)}
            <span><b>${name}<span data-lens-time></span></b><small>${desc}</small></span></button>`).join("")}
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
              <span data-activity role="img" hidden></span>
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
          <div class="vl-status"><span role="status">Loading your lesson…</span><button hidden data-retry>Retry footage</button><button hidden data-stop>Stop recording</button></div>
        </div>
        <div class="vl-compare">
          <div class="vl-label">Frame comparison <span data-same></span></div>
          <div class="vl-cards">
            <button data-side="player">${thumb()}<span><b>Player camera</b><span data-vision></span></span></button>
            <strong>VS</strong>
            <button data-side="observer">${thumb(true)}<span><b>Observer view</b><span data-vision></span></span></button>
          </div>
          <div data-wait><span>Both camera views need footage. You can still review recorded data.</span>
            <button data-timeline hidden>Full timeline</button></div>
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
      <a class="button primary" href="${link}">Open report</a> <button class="button secondary">Import another replay</button> <a class="button secondary" href="#/home?library=video">My replays</a></section>`;
    root.querySelector("button").onclick = app.chooseReplay;
    return;
  }
  const {pid,series,moment,focus,rate} = plan;
  const choices = analysis.players.map(row =>
    `<option value="${esc(String(row.pid))}" ${String(row.pid) === pid ? "selected" : ""}>${esc(row.name || row.display_name || "Player "+row.pid)}</option>`).join("");
  const canSave = plan.supported && drill && String(drill.playerPid) === pid && drill.sourceCaseId === caseId;
  root.innerHTML = layout(plan,analysis,link,choices,canSave,esc,context.focusCheck);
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
  let highlights = {};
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
  const showActivity = bindActivity(el("[data-activity]"), plan, analysis.lesson_activity);
  function annotate(n) {
    showActivity(n);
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
    const whole = clip && clip === matchClip;
    const review = whole ? highlights[id] : null;
    const chapter = whole && review == null ? {...clip,loops:clip.loops.filter(n =>
      n >= moment.start_loop && n <= moment.end_loop)} : clip;
    const lesson = coachLesson(plan,chapter?.loops.length ? chapter : null,lens,review);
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
      button.setAttribute("aria-label",["Evidence","Meaning","Next time"][i] + " · "+timeAt(loops[frame])+" · "+(step.observer?"Observer":"Player")+" · "+step.text);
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
  const longTrack = dataTrack(plan,analysis.replay.duration_seconds);
  const dataButton = el("[data-timeline]");
  let wide = false, px = () => 0;
  function chart() {
    const start = loops[0], end = loops.at(-1);
    const rows = wide ? plan.samples : series;
    px = loop => Math.max(0,Math.min(840,840 * (loop-start)/(end-start)));
    const max = rows.reduce((n,s)=>Math.max(n,...[s.food_used,s.food_made].filter(Number.isFinite)),1);
    for (const [attr,key] of [["cap","food_made"],["used","food_used"]]) {
      let path = "", previous;
      for (const row of rows) {
        const n = row.second * 16;
        if (n>end || !Number.isFinite(row[key])) continue;
        const x = px(n);
        const y = 118 - 105 * row[key] / max;
        if (previous==null) path = `M${x} ${y}`;
        else if (n-previous>240) path += `H${px(previous+240)} M${x} ${y}`;
        else path += `H${x} V${y}`;
        previous = n;
      }
      el("[data-"+attr+"]").setAttribute("d", path ? path+"H"+px(previous+240) : "");
    }
  }
  dataButton.onclick = () => {
    if (clip || !longTrack) return;
    const at = loops[index];
    pause();
    wide = !wide;
    loops = wide ? longTrack : plan.loops;
    index = near(wide ? at : focus);
    timeline();
    show(index);
  };

  let loops = plan.loops, clip = null, index = 0, playing = false, slow = false, timer, observer = false;
  const near = target => loops.reduce((best,n,i) => Math.abs(n-target)<Math.abs(loops[best]-target)?i:best,0);
  let deadline = 0;
  function pause() {
    deadline = 0;
    clearTimeout(timer);
    playing = false;
    play.innerHTML = icon("play",22);
    play.setAttribute("aria-label",play.title = "Play");
  }
  function schedule() {
    clearTimeout(timer);
    if (!isCurrent() || index >= loops.length-1) return pause();
    if (playing) {
      // Account for the last image decode while preserving every captured frame.
      const now = performance.now();
      const step = (loops[index+1]-loops[index]) * (slow?2000:1000) / rate;
      deadline = Math.max((deadline || now) + step, now + 1);
      timer = setTimeout(() => show(index+1), deadline - now);
    }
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
    el("[data-time]").textContent = time + (wide ? " · Match data" : clip && clip === matchClip ? " · Full match" : " · Lesson");
    annotate(n);
    if (clip) {
      img.src = src(index);
      compare(n);
    } else {
      const sample = sampleAt(wide ? plan.samples : series,n);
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
    el("[data-end]").title = clip && clip === matchClip
      ? "Recorded camera through the game result. Replay archive length " + analysis.replay.duration
      : wide ? "Replay data only · no game footage" : "End of the video lesson";
    if (!clip) chart();
    dataButton.hidden = !longTrack || !!clip;
    dataButton.textContent = wide ? "Back to lesson" : "Full timeline · "+(analysis.replay.duration || "all data");
    el(".vl-cards").hidden = !clip;
    el("[data-wait]").hidden = !!clip;
    el("[data-same]").textContent = "";
    panel.classList.toggle("vl-data",!clip);
    el("[data-suggest]").hidden = !clip;
    updateView();
    const whole = clip && clip === matchClip;
    highlights = whole ? matchHighlights(plan,clip) : {};
    all("[data-lens]").forEach(b => {
      const n = b.dataset.lens === "economy" ? focus : highlights[b.dataset.lens];
      b.querySelector("[data-lens-time]").textContent = whole && n != null ? " · " + timeAt(n) : "";
      b.title = whole && n != null ? "Jump to " + timeAt(n) : lenses[b.dataset.lens][2];
    });
    selectLens(lens);
    if (matchButton) {
      matchButton.textContent = whole ? "Back to lesson · "+timeAt(focus) : "Full match · "+analysis.replay.duration;
      matchButton.title = whole ? "Jump back to the short lesson" : "Watch from the first recorded camera. Prepares locally on D: at 8 fps.";
    }
    const markers = whole || wide ? [[near(focus),moment.label,"economy"]] :
      [[0,"Before"],[near(focus),moment.label],[loops.length-1,"After"]];
    for (const [id,n] of Object.entries(highlights)) {
      const cue = frameCue(clip,n);
      const i = near(n);
      // Keep separate targets on shorter screens. Every highlight also has a
      // keyboard accessible Evidence button in its lens.
      if (!cue || markers.some(([at])=>Math.abs(at-i)*100 < 5*loops.length)) continue;
      markers.push([i,lenses[id][0]+" · "+cue.unit,id,cue.hidden]);
    }
    const row = el(".vl-jumps");
    row.replaceChildren();
    for (const [i,name,id,hidden] of markers.sort((a,b)=>a[0]-b[0])) {
      const button = document.createElement("button");
      button.setAttribute("aria-label",button.title = name + " · " + timeAt(loops[i]));
      button.style.left = 100*i/(loops.length-1) + "%";
      if (id) button.dataset.jump = id;
      button.onclick = () => {
        if (id) {
          observer = !!hidden;
          updateView();
          selectLens(id);
        }
        jump(i);
      };
      row.append(button);
    }
  }
  function fallback(message) {
    const at = loops[index];
    pause();
    clip = null;
    wide = !!longTrack;
    loops = longTrack || plan.loops;
    index = near(at);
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
    wide = false;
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
  const stop = el("[data-stop]");
  let requestId;
  const active = row => !["ready","failed","cancelled"].includes(row.phase);
  function progress(row) {
    requestId = row.id;
    stop.hidden = !active(row) || row.phase === "saving";
    const name = row.kind === "match" ? "Full match" : "Lesson";
    if (row.phase === "saving") {
      status.textContent = "Saving verified footage…";
    } else if (row.phase === "paused") {
      status.textContent = (row.reason || "Recording paused.") + " Auto-resume on display 2.";
    } else if (row.total > 0) {
      const second = row.phase === "observer";
      const percent = Math.min(99, Math.floor(50*((second ? 1 : 0) + row.completed/row.total)));
      status.textContent = (second ? "Observer" : "Player") + " · " + percent + "% on D: · Resumes on reopen";
    } else {
      status.textContent = name + (row.phase === "queued" ? " queued" : " preparing") + " · Display 2 only";
    }
  }
  stop.onclick = async () => {
    if (!requestId) return;
    stop.disabled = true;
    try {
      await app.api.cancelVideo(requestId);
    } catch (error) {
      status.textContent = error.message;
    } finally {
      stop.disabled = false;
    }
  };
  async function capture(whole=false, existing=null, startPlaying=false, savedOnly=false) {
    if (preparing || !isCurrent()) return;
    if (whole && clip && clip === matchClip) return returnToLesson();
    pause();
    preparing = true;
    if (matchButton) matchButton.disabled = true;
    retry.hidden = true;
    status.textContent = whole ? "Checking D: · The first recording can take several minutes." : "Loading your lesson…";
    let interrupted = !!existing;
    const fetchVideo = savedOnly => whole ? app.api.fullMatch(caseId,pid,plan.match.key,savedOnly)
      : app.api.captureClip(caseId,pid,moment.key,{background:true, saved_only:savedOnly});
    try {
      let result = existing ? {queued:true,job:existing} : (whole && matchClip) || await fetchVideo(savedOnly);
      if (!isCurrent()) return;
      if (result.queued) {
        let row = result.job;
        while (active(row)) {
          progress(row);
          if (row.phase === "paused") interrupted = true;
          await new Promise(resolve => setTimeout(resolve,1200));
          if (!isCurrent()) return;
          const {jobs} = await app.api.videoJobs();
          if (!isCurrent()) return;
          row = jobs.find(job => job.id === requestId && job.case_id === caseId && job.player_pid === pid);
          if (!row) throw Error("Reopen Video to check the saved recording.");
        }
        if (row.phase !== "ready") throw Error(row.reason || "Recording stopped.");
        stop.hidden = true;
        status.textContent = "Opening saved footage…";
        result = await fetchVideo(true);
      }
      if (!isCurrent()) return;
      if (whole) {
        if (!validMatch(plan,result)) throw Error("The two views did not cover the same full match.");
        matchClip = result;
        openVideo(result,0);
        if (startPlaying && !document.hidden && !interrupted) play.click();
      } else {
        if (!validClip(plan,result)) throw Error("The footage does not match this replay, player or time.");
        shortClip = result;
        openVideo(result,loops[index]);
      }
    } catch (error) {
      if (!isCurrent()) return;
      if (whole && shortClip) {
        status.textContent = error.message || "Reconnect D: and try Full match again.";
      } else {
        fallback(error.message || "Local footage unavailable. Check SC2, the replay version and map.");
      }
    } finally {
      requestId = null;
      preparing = false;
      stop.hidden = true;
      if (matchButton) matchButton.disabled = false;
    }
  }
  if (matchButton) matchButton.onclick = () => capture(true,null,true);

  async function openRecording() {
    // Return to the same request after a route change or a full Coach restart.
    if (matchButton) matchButton.disabled = true;
    const {jobs} = await app.api.videoJobs().catch(() => ({jobs:[]}));
    if (!isCurrent()) return;
    const pending = jobs.find(row => row.case_id === caseId && row.player_pid === pid &&
      row.kind === "match" && row.key === plan.match?.key && active(row));
    const requested = app.state.activeRoute?.query?.get("full");
    const savedFull = requested === "1" || (requested !== "0" && context.learning.match_recorded);
    if (pending || (plan.match && savedFull)) {
      try {
        const ready = await app.api.captureClip(caseId,pid,moment.key,{saved_only:true});
        if (!isCurrent()) return;
        if (validClip(plan,ready)) {
          shortClip = ready;
          openVideo(ready,focus);
        }
      } catch { /* Full matches can play even without a separate short clip. */ }
      return capture(true,pending,false,!pending);
    }
    const queued = jobs.find(row => row.case_id === caseId && row.player_pid === pid &&
      row.kind === "lesson" && row.key === moment.key && active(row));
    if (context.learning.map_unavailable && !queued) {
      if (matchButton) matchButton.disabled = false;
      return fallback(context.learning.map_unavailable);
    }
    return capture(false,queued);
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
    deadline = 0;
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
  function openTopic(id) {
    selectLens(id);
    if (!clip || clip !== matchClip) return;
    const point = id === "economy" ? focus : highlights[id];
    if (point == null) return;
    observer = id === "attention";
    updateView();
    jump(near(point));
  }
  all("[data-lens]").forEach(button => button.onclick = () => openTopic(button.dataset.lens));
  el("[data-cycle]").onclick = () => {
    const keys = Object.keys(lenses);
    openTopic(keys[(keys.indexOf(lens)+1)%keys.length]);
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
  void openRecording();
}
