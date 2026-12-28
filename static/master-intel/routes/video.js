import { render as report } from "./replay.js";
import { lessonPlan, validClip, clock, reading, sampleAt } from "../lesson.js";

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
  const {map,pid,series,moment,focus,rate} = plan;
  const choices = analysis.players.map(row =>
    `<option value="${esc(String(row.pid))}" ${String(row.pid) === pid ? "selected" : ""}>${esc(row.name || row.display_name || "Player "+row.pid)}</option>`).join("");
  const canSave = plan.supported && drill && String(drill.playerPid) === pid && drill.sourceCaseId === caseId;
  root.innerHTML = `<section class="vl" data-video-case="${esc(caseId)}" data-video-player="${esc(pid)}">
    <div class="vl-top"><strong>${esc(map)}</strong>
      <select aria-label="Review player">${choices}</select>
      <a href="${link}">Full report</a><button data-import>Import replay</button></div>
    <header><div><h1>${esc(plan.title)}</h1><p>${esc(plan.action)}</p></div>
      ${canSave ? '<button class="button primary" data-drill>Use this practice target</button>' : ""}</header>
    <div class="vl-stage">
      <div class="vl-media" hidden><img alt="Rendered replay frame" /></div>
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
      <div class="vl-strip"><b data-kind>Replay data · reconstruction</b><output data-clock></output>
        <button hidden data-view>Observer view</button>
        <button data-suggest aria-pressed="false">Show suggestion</button></div>
      <div data-tip hidden></div>
    </div>
    <div class="vl-controls"><button data-play>Play</button>
      <input type="range" min="0" step="1" value="0" aria-label="Replay position" />
      <button data-speed aria-pressed="false">½ speed</button></div>
    <div class="vl-jumps" aria-label="Lesson moments"></div>
    <div class="vl-status"><span role="status">Preparing local footage. Replay data is ready to play.</span><button hidden data-retry>Retry footage</button></div>
  </section>`;
  const panel = root.querySelector(".vl");
  const el = selector => panel.querySelector(selector);
  const slider = el("input");
  const play = el("[data-play]");
  const media = el(".vl-media");
  const view = el("[data-view]");
  const status = el('[role="status"]');
  const retry = el("[data-retry]");
  const img = el("img");
  let retryTimer;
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
    play.textContent = "Play";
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
    if (clip) {
      img.src = clip.base_url + String(index).padStart(6,"0") + ".jpg";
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
    const markers = [[0,"Before"],[near(focus),moment.label],[loops.length-1,"After"]];
    const row = el(".vl-jumps");
    row.replaceChildren();
    for (const [i,name] of markers) {
      const button = document.createElement("button");
      button.textContent = clock(loops[i],rate)+"  ·  "+name;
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
    el("[data-kind]").textContent = "Replay data · reconstruction";
    status.textContent = message;
    retry.hidden = false;
    timeline();
    show(near(at));
  }
  function updateView() {
    media.classList.toggle("observer",observer);
    el("[data-kind]").textContent = observer ? "SC2 · Observer · fog removed" : "SC2 · Player camera";
    view.textContent = observer ? "Player view" : "Observer view";
    img.alt = observer ? "Observer frame with fog removed" : "Player camera frame";
  }
  async function capture() {
    clearTimeout(retryTimer);
    retry.hidden = true;
    status.textContent = "Rendering locally. Replay data is ready to play.";
    try {
      const result = await app.api.captureClip(caseId,pid,moment.key);
      if (!isCurrent()) return;
      if (!validClip(plan,result)) return fallback("The footage does not match this replay, player or time.");
      const at = loops[index];
      pause();
      clip = result;
      loops = result.loops;
      observer = false;
      updateView();
      media.hidden = view.hidden = false;
      el(".vl-graph").hidden = true;
      status.textContent = "Rendered by SC2 at recorded camera positions. Switch views to compare the same moment.";
      timeline();
      show(near(at));
    } catch (error) {
      if (!isCurrent()) return;
      if (error.body?.code === "game_open") {
        status.textContent = error.message;
        retry.hidden = false;
        retryTimer = setTimeout(function checkAgain() {
          if (!isCurrent()) return;
          if (document.hidden || playing) retryTimer = setTimeout(checkAgain, 30000);
          else void capture();
        }, 30000);
      } else {
        fallback(error.status === 503 || error.status === 409 ? error.message :
          "Local footage unavailable. Check the SC2 installation, replay version and map.");
      }
    }
  }
  img.onload = schedule;
  img.onerror = () => { if (clip && isCurrent()) fallback("A captured frame is missing. Reopen the report to check the clip."); };
  play.onclick = () => {
    if (playing) return pause();
    playing = true;
    play.textContent = "Pause";
    if (index === loops.length-1) show(0);
    else if (!clip || img.complete) schedule();
  };
  slider.oninput = () => jump(slider.valueAsNumber);
  el("[data-speed]").onclick = event => {
    slow = !slow;
    event.currentTarget.setAttribute("aria-pressed",String(slow));
  };
  view.onclick = () => { observer = !observer; updateView(); };
  el("[data-tip]").textContent = (plan.supported ? "Try this · " : "Review · ") + plan.title;
  el("[data-suggest]").onclick = event => {
    const tip = el("[data-tip]");
    tip.hidden = !tip.hidden;
    event.currentTarget.setAttribute("aria-pressed",String(!tip.hidden));
    event.currentTarget.textContent = tip.hidden ? "Show suggestion" : "Hide suggestion";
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
  el("select").onchange = async event => {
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
      app.setActiveDrill(drill);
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
