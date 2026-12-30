import { compareLocalReplays } from "./local-comparison.js";

function gameOptions(games, selected, safe) {
  return games.map(g => `<option value="${g.case_id}" ${g.case_id === selected ? "selected" : ""}>${safe(g.display_name || g.map)} · ${safe(g.patch || "Unknown patch")} · ${g.case_id.slice(0,8)}</option>`).join("");
}

function comparisonMarkup(model, app) {
  const { safe } = app;
  if (model.status !== "calculated")
    return `<div class="notice warn"><strong>Comparison withheld.</strong> ${safe(model.reason)}</div>`;
  const { mine, reference, rows } = model;
  const source = (label, player) => `<div class="evidence-row">
    <div><strong>${label} · ${safe(player.name)}</strong><small>Player ${player.pid} · Case ${player.caseId}</small></div>
    <a class="button secondary" href="${app.routePath("replay",player.caseId)}">Open ${label.toLowerCase()}</a></div>`;
  return `<div class="list-stack">
    <h2>At 5:00 on the tracker clock</h2>
    <p>${safe([mine.map,mine.mode,mine.race,mine.matchup,"Patch " + mine.patch].join(" · "))}</p>
    <div class="status-grid">${source("Your replay",mine)}${source("Reference",reference)}</div>
    <div class="performance-table" role="region" tabindex="0" aria-label="Replay measurements">
      <table><caption>Difference = your reading minus the reference. A dash means the reading could not be confirmed.</caption>
        <thead><tr><th scope="col">Measure</th><th scope="col">You</th><th scope="col">Reference</th><th scope="col">Difference</th></tr></thead>
        <tbody>${rows.map(row => `<tr><th scope="row">${row.label}</th><td>${row.mine ?? "—"}</td>
          <td>${row.reference ?? "—"}</td><td>${row.delta > 0 ? "+" : ""}${row.delta ?? "—"}</td></tr>`).join("")}</tbody>
      </table>
    </div>
    <p>These two replay samples show what differed. They cannot establish a cause, rank or improvement. Video time can differ from tracker time.</p>
  </div>`;
}

export async function render({ root, route, app }) {
  const token = app.state.routeToken;
  await app.refreshSummary(["recent","players"]);
  if (token !== app.state.routeToken) return;
  const { safe, state } = app;
  const requested = route.query?.get("case");
  const packId = route.query?.get("player");
  const rows = state.recent.length < 20 ? state.recent
    : (await app.api.recent(100).catch(() => null))?.games ?? state.recent;
  if (token !== state.routeToken) return;
  const games = rows.filter(g => g.integrity_status === "verified_local" &&
    g.source_evidence_class === "observed_replay" && /^[a-f0-9]{16}$/.test(g.case_id));
  if (requested && /^[a-f0-9]{16}$/.test(requested) && !games.some(g => g.case_id === requested)) {
    const detail = await app.api.caseDetail(requested).catch(() => null);
    if (token !== state.routeToken) return;
    if (detail?.ok && detail.manifest?.case_id === requested && detail.analysis?.source?.evidence_class === "observed_replay")
      games.unshift(detail.manifest);
  }
  const missingTarget = requested && !games.some(g => g.case_id === requested);
  const noGames = state.loads.recent.hasValue ? "Import an observed replay" : "Replay library unavailable";
  const noPlayers = state.loads.players.hasValue ? "No player pack available" : "Player library unavailable";
  const players = state.players;
  root.innerHTML = `
    <section class="route-head">
      <div><span class="eyebrow">Local replay evidence</span><h1>Compare two openings</h1>
        <p>Choose two games on the same map with the same race, matchup, and compatible patch. Coach checks the exact patch and both lineups.</p></div>
      <button class="button secondary" id="compareImportReplay">Import replay</button>
    </section>
    ${app.resourceIssueMarkup(["recent","players"])}
    <div class="list-stack">
      <section class="compare-card">
        <div class="filter-row">
          <div class="field grow"><label for="compareReplay">Your replay</label>
            <select id="compareReplay" ${games.length ? "" : "disabled"}>
              ${missingTarget ? '<option value="">Requested replay unavailable</option>' : ""}
              ${games.length ? gameOptions(games,requested,safe) : `<option value="">${noGames}</option>`}
            </select></div>
          <a class="button secondary" id="compareIdentity">Check your player</a>
          <button class="button secondary" id="findReferences">Find compatible players</button>
        </div>
        <div class="filter-row">
          <div class="field grow"><label for="referenceReplay">Reference replay</label><select id="referenceReplay"></select></div>
          <div class="field grow"><label for="referencePlayer">Reference player</label><select id="referencePlayer"></select></div>
          <button class="button primary" id="compareLocal">Compare at 5:00</button>
        </div>
        <div role="status" aria-live="polite" id="localResult"></div>
        <p>Only saved replay samples at tracker time 5:00 count. Choosing a reference player here leaves both saved player selections unchanged.</p>
      </section>
      <details class="replay-disclosure" ${packId ? "open" : ""}>
        <summary>Check a player pack</summary>
        <div class="replay-disclosure-body"><section class="compare-card">
          <div class="filter-row">
            <div class="field grow"><label for="comparePlayer">Player-pack reference</label>
              <select id="comparePlayer" ${players.length ? "" : "disabled"}>${players.length
                ? players.map(p => `<option value="${safe(p.player_id)}" ${p.player_id === packId ? "selected" : ""}>${safe(p.display_name)} · ${safe(p.race)} · ${p.synthetic || p.pack_synthetic ? "Demo" : safe(p.identity_label)}</option>`).join("")
                : `<option value="">${noPlayers}</option>`}</select></div>
            <button class="button secondary" id="runComparison">Check compatibility</button>
            <button class="button secondary" id="compareImportPack">Import player pack</button>
          </div>
          <div id="comparisonResult" role="status"></div>
          <p>This check reads pack declarations only. It does not fabricate a performance comparison or verify master rank.</p>
        </section></div>
      </details>
    </div>`;
  const get = id => root.querySelector("#" + id);
  get("compareImportReplay").addEventListener("click", app.chooseReplay);
  get("compareImportPack").addEventListener("click", app.choosePlayerPack);
  app.wireResourceRetry(root);
  const target = get("compareReplay"), ref = get("referenceReplay"), pid = get("referencePlayer");
  const local = get("compareLocal"), result = get("localResult");
  const pack = get("comparePlayer"), check = get("runComparison"), packResult = get("comparisonResult");
  const current = select => games.find(g => g.case_id === select.value);
  let request = 0, packRequest = 0;
  function resetLocal() {
    ++request;
    get("findReferences").disabled = !current(target) || games.length < 2;
    local.disabled = !current(target) || !current(ref) || !pid.value;
    result.textContent = !current(target) ? "Choose an available replay to begin."
      : games.length < 2 ? "Import another compatible replay. Demos and cases needing repair are excluded."
      : !pid.value ? "Choose a reference player from another replay. Games on the same map and patch appear first."
      : "Ready to check both replay records.";
  }
  function setPlayers() {
    const roster = current(ref)?.players;
    pid.innerHTML = '<option value="">Choose a player</option>' + (Array.isArray(roster) ? roster.map(p =>
      `<option value="${safe(p.pid)}">${safe(p.name)} · ${safe(p.race)} · Player ${safe(p.pid)}</option>`).join("") : "");
    pid.disabled = !roster?.length;
    resetLocal();
  }
  function resetPack() {
    ++packRequest;
    packResult.textContent = "";
    check.disabled = !current(target) || !pack.value || app.resourceStale("players");
  }
  function setReferences() {
    const selected = current(target);
    const rank = g => Number(g.map === selected?.map && g.patch === selected?.patch);
    const options = games.filter(g => selected && g !== selected).sort((a,b) => rank(b) - rank(a));
    const identity = get("compareIdentity");
    identity.hidden = !selected;
    if (selected) identity.href = app.routePath("replay",selected.case_id);
    ref.disabled = !options.length;
    ref.innerHTML = options.length ? gameOptions(options,"",safe) : '<option value="">No second replay</option>';
    setPlayers();
    resetPack();
  }
  async function read(game) {
    const detail = await app.api.caseDetail(game.case_id);
    if (detail.manifest?.case_id !== game.case_id || detail.manifest.metadata_revision !== game.metadata_revision)
      throw new Error("A replay changed. Reopen Compare to refresh the player list.");
    return detail;
  }
  target.addEventListener("change", setReferences);
  ref.addEventListener("change", setPlayers);
  pid.addEventListener("change", resetLocal);
  pack.addEventListener("change", resetPack);
  setReferences();
  // This is a search over ordinary saved replays. Never select the owner,
  // reinterpret a player pack or infer skill from a compatible sample.
  const find = get("findReferences");
  find.addEventListener("click",async () => {
    const selected = current(target);
    if (!selected) return;
    const sequence = ++request;
    const expired = () => token !== state.routeToken || sequence !== request;
    const candidates = games.filter(g=>g!==selected && g.map===selected.map && g.patch===selected.patch);
    const found = [];
    let unavailable = 0;
    find.disabled = true;
    local.disabled = true;
    result.textContent = "Checking your player and replay…";
    try {
      const mine = await read(selected);
      if (expired()) return;
      if (!mine.selected_player_pid || mine.selection_authority !== "player_report") {
        result.textContent = "Open Check your player and choose yourself first.";
        return;
      }
      for (const [i,game] of candidates.entries()) {
        result.textContent = "Checking saved replays · "+(i+1)+" of "+candidates.length;
        let other;
        try { other = await read(game); }
        catch { unavailable++; }
        if (expired()) return;
        if (!other) continue;
        for (const player of other.analysis?.players || []) {
          const model = compareLocalReplays(mine,other,String(player.pid));
          if (model.status === "calculated") found.push(model.reference);
        }
      }
      const notice = unavailable ? " "+unavailable+" could not be checked. Reopen Compare to refresh." : "";
      if (!found.length) {
        result.textContent = "No compatible player found among these imports. Both games need matching conditions and a 5:00 sample."+notice;
        return;
      }
      result.innerHTML = '<p>Choose a matching replay sample. These local players have no verified rank here.' + notice + '</p><div class="button-row">' +
        found.map((item,i)=>`<button class="button secondary" data-reference="${i}">${safe(item.name)} · ${safe(item.map)} · ${safe(item.caseId.slice(0,8))}</button>`).join("")+"</div>";
      result.querySelectorAll("[data-reference]").forEach(button => button.onclick = () => {
        if (expired()) return;
        const item = found[Number(button.dataset.reference)];
        ref.value = item.caseId;
        setPlayers();
        pid.value = String(item.pid);
        resetLocal();
        if (!local.disabled) { local.focus(); local.click(); }
      });
    } catch (error) {
      if (!expired()) result.textContent = "Could not search saved replays. "+error.message;
    } finally {
      if (!expired()) {
        find.disabled = false;
        local.disabled = !current(target) || !current(ref) || !pid.value;
      }
    }
  });
  local.addEventListener("click", async () => {
    const id = ++request;
    local.disabled = true;
    result.textContent = "Checking both saved replays…";
    try {
      const [mine, other] = await Promise.all([read(current(target)), read(current(ref))]);
      if (id !== request || token !== state.routeToken) return;
      result.innerHTML = comparisonMarkup(compareLocalReplays(mine,other,pid.value),app);
    } catch (error) {
      if (id === request) result.textContent = "Comparison unavailable. " + error.message;
    } finally {
      if (id === request) local.disabled = false;
    }
  });
  check.addEventListener("click", async () => {
    const player = players.find(p => p.player_id === pack.value);
    if (!player || player.synthetic || player.pack_synthetic) {
      packResult.textContent = "Demo records are for practice only. Master comparison is withheld.";
      return;
    }
    const id = ++packRequest;
    check.disabled = true;
    packResult.textContent = "Checking player-pack declarations…";
    try {
      const [detail, { referenceReadiness }] = await Promise.all([read(current(target)),import("./replay.js")]);
      if (id !== packRequest || token !== state.routeToken) return;
      packResult.innerHTML = detail.selection_authority === "player_report" && detail.selected_player_pid &&
        detail.analysis?.source?.evidence_class === "observed_replay"
        ? referenceReadiness(detail.analysis,detail.selected_player_pid,[player],app,detail.manifest)
        : "Choose your player in a saved replay before checking a pack.";
    } catch (error) {
      if (id === packRequest) packResult.textContent = "Pack check unavailable. " + error.message;
    } finally {
      if (id === packRequest) check.disabled = false;
    }
  });
}
