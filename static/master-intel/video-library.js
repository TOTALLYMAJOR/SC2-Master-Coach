// The library is a view of verified local cases and the existing desktop queue.
// A saved receipt never grants playback or requests a fresh full match.
const phases = {
  queued:"Queued", starting:"Starting", lesson:"Preparing lesson", player:"Player view",
  observer:"Observer view", paused:"Paused", saving:"Saving"
};
const names = {
  saved:"Lesson saved", choose:"Choose a player", missing:"Ready to prepare", report:"Report only",
  legacy:"Earlier format", repair:"Re-import needed", incomplete:"Incomplete clip", map:"Map not cached"
};

export function libraryRows(games, jobs, filter="all", query="") {
  const find = query.trim().toLowerCase();
  const active = jobs.filter(row => Object.hasOwn(phases,row.phase));
  return games.map(game => {
    const samePlayer = job => job.case_id === game.case_id && job.player_pid === game.player_pid &&
      (job.kind === "lesson" ? job.key === game.key : job.kind === "match" && game.match_key && job.key === game.match_key);
    const pending = active.filter(samePlayer);
    const last = jobs.findLast(samePlayer);
    const failure = !pending.length && last?.phase === "failed" ? last.reason : "";
    return {game,pending,failure};
  }).filter(({game,pending}) => {
    if (find && ![game.map,game.matchup,game.case_id].some(s => String(s || "").toLowerCase().includes(find))) return false;
    if (filter === "saved") return game.state === "saved" || game.match_recorded;
    if (filter === "pending") return pending.length;
    if (filter === "missing") return game.state === "missing" && !pending.some(row => row.kind === "lesson");
    return filter === "all" || game.state === filter;
  }).sort((a,b) => rank(a) - rank(b));
}
function rank({game,pending}) {
  if (pending.length) return 0;
  if (game.match_recorded) return 1;
  if (game.state === "saved") return 2;
  return 3;
}

export async function render({root, app}) {
  const token = app.state.routeToken;
  const here = () => token === app.state.routeToken;
  const {api, safe} = app;
  const [library,queue] = await Promise.all([api.videoLibrary(),api.videoJobs().catch(() => null)]);
  if (!here()) return;
  let {games} = library, jobs = queue?.jobs || [];
  root.innerHTML = `
    <section class="route-head compact"><div><span class="eyebrow">Coach Lens · Local library</span>
      <h1>My replays</h1><p>Choose your player once per replay. Short lessons prepare automatically. Select Full match in Video to record a whole game on D:.</p></div>
      <div class="button-row"><a class="button secondary" href="#/home">Home</a><button class="button primary" data-import>Import replay</button></div>
    </section>
    <section class="panel vl-library" aria-label="Local replays">
      <div class="vl-filter">
        <label>Find a replay<input type="search" placeholder="Map, matchup or replay ID" data-search></label>
        <label>Show<select data-filter>
          <option value="all">All replays</option><option value="saved">Saved video</option>
          <option value="pending">In progress</option><option value="missing">Needs a lesson</option>
          <option value="choose">Needs a player</option><option value="legacy">Earlier reports</option>
        </select></label>
        <div class="button-row"><button class="button secondary" data-refresh>Refresh</button>
          <button class="button secondary" data-batch="missing" hidden></button>
          <button class="button secondary" data-batch="legacy" hidden></button>
        </div>
      </div>
      <p data-total></p>
      <p data-notice role="status"></p>
      <div data-rows class="list-stack"></div>
    </section>`;
  const el = s => root.querySelector(s);
  const field = el("[data-search]"), filter = el("[data-filter]"), list = el("[data-rows]");
  const note = el("[data-notice]");
  function row({game:g,pending,failure}) {
    const id = encodeURIComponent(g.case_id);
    const title = safe(g.map || "Replay " + g.case_id.slice(0,8));
    const subtitle = [g.matchup, g.duration && app.formatDuration(g.duration), g.imported_at && app.formatDate(g.imported_at)].filter(Boolean).join(" · ");
    const link = (label,href,main=false) => `<a class="button ${main?"primary":"secondary"}" href="${href}">${label}</a>`;
    const controls = [];
    if (g.state === "legacy") controls.push(`<button class="button secondary" data-rebuild="${id}">Rebuild report</button>`);
    else if (g.state === "repair") controls.push('<button class="button secondary" data-import>Import original</button>');
    else {
      if (g.match_recorded) controls.push(link("Watch full match","#/video/"+id+"?full=1",true));
      if (g.state !== "report") {
        const action = g.state === "choose" ? "Choose player" : g.state === "saved" ? "Watch lesson"
          : g.state === "map" ? "Open timeline" : g.state === "missing" && !pending.length ? "Prepare lesson" : "Open Video";
        controls.push(link(action,"#/video/"+id+"?full=0",!g.match_recorded && g.state === "saved"));
        if (g.player_pid && g.matchup !== "FFA") controls.push(link("Compare","#/compare?case="+id));
      }
      controls.push(link("Report","#/replay/"+id));
    }
    const status = pending.map(j => {
      const percent = j.total > 0 ? " · " + Math.min(99,Math.floor(50*((j.phase==="observer"?1:0)+j.completed/j.total)))+"%" : "";
      return `<div class="vl-job"><span>${j.kind==="match"?"Full match":"Lesson"} · ${phases[j.phase]}${percent}
        ${j.phase==="paused" ? " · "+safe(j.reason || "Waiting for idle")+" Auto-resume on display 2." : ""}</span>
        ${j.phase === "saving" ? "" : `<button class="button secondary" data-cancel="${safe(j.id)}">Stop recording</button>`}</div>`;
    }).join("");
    return `<article class="list-row" data-replay="${id}">
      <div><strong>${title}</strong><small>${safe(subtitle || "Stored locally")}</small>
      ${status}${failure ? '<small class="vl-job-error">'+safe(failure)+'</small>' : ""}</div>
      <div class="button-row"><span class="badge ${g.state==="saved"?"good":""}">${names[g.state] || "Check replay"}</span>${controls.join("")}</div>
    </article>`;
  }

  let timer, loading = false, busy = false, needGames = false;
  const inProgress = rows => rows.some(j => Object.hasOwn(phases,j.phase));
  function draw() {
    const rows = libraryRows(games,jobs,filter.value,field.value);
    const eligible = rows.filter(r => r.game.state === "missing" && !r.pending.some(j=>j.kind==="lesson"));
    const older = rows.filter(r => r.game.state === "legacy");
    el("[data-total]").textContent = rows.length + " of " + games.length + " replays · Latest 100 imports" +
      (older.length ? " · Rebuilding keeps a copy of your old report and leaves your replay untouched." : "");
    for (const [mode,count,label] of [["missing",eligible.length,"Prepare lessons"],["legacy",older.length,"Rebuild reports"]]) {
      const button = el('[data-batch="'+mode+'"]');
      button.textContent = label+" ("+count+")";
      button.hidden = count < 2;
    }
    const focus = list.contains(document.activeElement) ? document.activeElement : null;
    const ref = focus?.closest("article")?.dataset.replay;
    const action = focus?.getAttribute("href") || focus?.dataset.cancel || focus?.textContent;
    list.innerHTML = rows.map(row).join("") || '<div class="empty-state"><strong>' +
      (games.length ? "No matching replays. Try a different filter." : "Import your first replay to start a lesson.") + '</strong></div>';
    if (ref) {
      const target = [...list.querySelectorAll("article")].find(node=>node.dataset.replay===ref);
      const next = [...target?.querySelectorAll("button,a") || []].find(b=>(b.getAttribute("href") || b.dataset.cancel || b.textContent)===action);
      (next || target?.querySelector("a, button") || field).focus({preventScroll:true});
    }
    el(".vl-library").querySelectorAll("button").forEach(b=>b.disabled=busy);
  }
  function schedule() {
    clearTimeout(timer);
    if (here() && !busy && (needGames || inProgress(jobs))) timer = setTimeout(()=>refresh(false),2500);
  }
  async function refresh(all=true) {
    if (!here() || loading || busy) { if (all) needGames=true; return; }
    loading = true;
    try {
      const {jobs:next} = await api.videoJobs();
      if (!here() || busy) return;
      const changed = JSON.stringify(jobs)!==JSON.stringify(next);
      needGames ||= all || jobs.some(prev => inProgress([prev]) && !next.some(j=>j.id===prev.id && inProgress([j])));
      jobs=next;
      if (needGames) {
        const result = await api.videoLibrary();
        if (!here() || busy) return;
        games=result.games;
        needGames=false;
      } else if (!changed) return;
      draw();
    } catch (error) {
      if (here()) note.textContent = "Could not refresh. "+error.message;
    } finally { loading=false; schedule(); }
  }
  async function process(button) {
    if (busy || !here()) return;
    busy=true;
    clearTimeout(timer);
    const mode = button.dataset.batch;
    const rebuild = !!button.dataset.rebuild || mode==="legacy";
    const tasks = button.dataset.cancel ? [button.dataset.cancel] : button.dataset.rebuild ? [button.dataset.rebuild]
      : libraryRows(games,jobs,mode,field.value).map(r=>r.game);
    let count = 0, failed = 0, message = "";
    try {
      for (const task of tasks) {
        if (!here()) return;
        note.textContent = (rebuild?"Rebuilding reports":button.dataset.cancel?"Stopping":"Queuing lessons")+" · "+(count+failed+1)+" / "+tasks.length;
        el(".vl-library").querySelectorAll("button").forEach(b=>b.disabled=true);
        try {
          if (button.dataset.cancel) await api.cancelVideo(task);
          else if (rebuild) await api.rebuildCase(task.case_id || task);
          else await api.captureClip(task.case_id,task.player_pid,task.key,{background:true});
          count++;
        } catch (error) {
          failed++;
          message=error.message;
          if (error.status===503 || !error.status) break;
        }
      }
      if (here()) note.textContent = (button.dataset.cancel ? (count ? "Recording stopped." : "Could not stop recording.")
        : count+(rebuild?" reports rebuilt. Choose your player to continue.":" lessons requested. You can leave this screen."))
        + (failed ? " "+(tasks.length-count)+" remaining. "+message : "");
    } finally {
      busy=false;
      if (here()) { draw(); needGames=true; await refresh(); }
    }
  }
  field.oninput = filter.onchange = draw;
  root.querySelector("[data-import]").onclick = app.chooseReplay;
  el(".vl-library").onclick = event => {
    const button=event.target.closest("button");
    if (!button || busy) return;
    if (button.hasAttribute("data-import")) return app.chooseReplay();
    if (button.hasAttribute("data-refresh")) { note.textContent=""; return refresh(); }
    void process(button);
  };
  if (!queue) note.textContent="The recording queue is unavailable. Your reports are still here.";
  draw();
  schedule();
}
