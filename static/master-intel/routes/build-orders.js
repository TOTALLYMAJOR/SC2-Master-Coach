const CATALOG_PATH = "/master-intel/assets/starcraft2-ai-build-orders.json";
const STRUCTURES = new Set([
  "assimilator", "banelingnest", "barracks", "commandcenter", "cyberneticscore",
  "darkshrine", "engineeringbay", "evolutionchamber", "extractor", "factory",
  "fleetbeacon", "forge", "gateway", "ghostacademy", "hatchery", "hydraliskden",
  "infestationpit", "nexus", "nydusnetwork", "photoncannon", "pylon", "refinery", "roachwarren",
  "roboticsbay", "roboticsfacility", "spawningpool", "spire", "stargate",
  "starport", "supplydepot", "twilightcouncil",
]);
let catalogRequest;

function loadCatalog() {
  if (!catalogRequest) {
    catalogRequest = fetch(CATALOG_PATH).then(async (response) => {
      if (!response.ok) throw new Error("Local build-order catalog unavailable.");
      const catalog = await response.json();
      if (catalog.schema !== 1 || !Array.isArray(catalog.builds) || !catalog.builds.length) {
        throw new Error("Local build-order catalog has no supported records.");
      }
      return catalog;
    }).catch((error) => {
      catalogRequest = undefined;
      throw error;
    });
  }
  return catalogRequest;
}

function time(second) {
  return `${Math.floor(second / 60)}:${String(second % 60).padStart(2, "0")}`;
}

function entityKey(value) {
  return String(value || "").toLowerCase().replace(/[^a-z0-9]/g, "");
}

export function compareBuildStarts(build, evidence) {
  if (!evidence || evidence.evidenceClass !== "observed_replay"
      || build.race !== evidence.race || !build.matchups.includes(evidence.matchup)) return [];
  const actual = new Map();
  for (const event of evidence.events || []) {
    const key = entityKey(event.unit_type);
    if (!STRUCTURES.has(key) || event.phase !== "started"
        || event.evidence_class !== "observed_replay"
        || !Number.isInteger(event.second) || event.second <= 0) continue;
    actual.set(key, Math.min(event.second, actual.get(key) ?? Infinity));
  }

  const seen = new Set();
  const rows = [];
  for (const step of build.steps) {
    const key = entityKey(step.entity || step.label);
    if (!STRUCTURES.has(key) || seen.has(key)) continue;
    seen.add(key);
    const label = step.label.toLowerCase();
    if (/[+/,]|\bx\d+\b|\b(?:2nd|3rd|4th|5th|second|third|fourth|fifth)\b/.test(label)
        || !actual.has(key)) continue;
    rows.push({ label: step.label, referenceSecond: step.second, actualSecond: actual.get(key) });
  }
  return rows;
}

function option(build, app) {
  return `<option value="${app.safe(build.id)}">${app.safe(build.title)}</option>`;
}

function buildDetail(build, evidence, app, source) {
  const rows = compareBuildStarts(build, evidence);
  const scale = Math.max(300, ...rows.flatMap((row) => [row.referenceSecond, row.actualSecond]));
  const comparison = evidence && `<h3>First recorded starts</h3>
    ${rows.length ? `<ul class="list-stack build-timings">${rows.map((row) => {
      const difference = row.actualSecond - row.referenceSecond;
      const offset = difference === 0 ? "Same time" : `${Math.abs(difference)}s ${difference > 0 ? "later" : "earlier"}`;
      return `<li>
        <strong>${app.safe(row.label)}</strong>
        <span>Replay ${time(row.actualSecond)} · Reference ${time(row.referenceSecond)} · ${offset}</span>
        <span class="build-time-track" aria-hidden="true">
          <i class="build-time-actual" style="left:${row.actualSecond / scale * 100}%"></i>
          <i class="build-time-reference" style="left:${row.referenceSecond / scale * 100}%"></i>
        </span>
      </li>`;
    }).join("")}</ul>` : "<p>No comparable structure starts were recorded for this selection.</p>"}`;
  const url = `${source}?build=${encodeURIComponent(build.id)}`;
  return `<div class="build-detail">
    <h3>${app.safe(build.title)}</h3>
    <p>${app.safe(build.matchups.join(" · "))} · <a href="${app.safe(url)}" target="_blank" rel="noopener noreferrer">StarCraft2.ai source</a></p>
    ${comparison || ""}
    <details ${evidence ? "" : "open"}><summary>Published timing steps</summary>
      <ol class="list-stack build-timings">${build.steps.map((step) => `<li>
        <strong>${app.safe(step.label)}</strong><span>${time(step.second)}${Number.isInteger(step.supply) ? ` · ${step.supply} supply` : ""}</span>
      </li>`).join("")}</ol>
    </details>
  </div>`;
}

export async function mountBuildOrders(root, app, { evidence, selectedId } = {}) {
  root.innerHTML = '<p role="status">Loading local build orders…</p>';
  try {
    const catalog = await loadCatalog();
    if (!root.isConnected) return;
    const candidates = evidence
      ? catalog.builds.filter((build) => build.race === evidence.race && build.matchups.includes(evidence.matchup))
      : catalog.builds;
    if (!candidates.length) {
      root.innerHTML = '<p>No build matches the replay race and matchup.</p><a href="#/build-orders">Browse all build orders</a>';
      return;
    }
    const races = [...new Set(candidates.map((build) => build.race))];
    root.innerHTML = `<p>${candidates.length} local build references. Published timings are reference examples. Replay differences depend on build, patch and game context.</p>
      <label class="build-picker">Build order<select><option value="">${evidence ? "Choose the build you intended to play" : "Choose a build"}</option>
        ${races.map((race) => `<optgroup label="${app.safe(race)}">${candidates.filter((build) => build.race === race).map((build) => option(build, app)).join("")}</optgroup>`).join("")}
      </select></label><div class="build-order-result" aria-live="polite"></div>`;
    const select = root.querySelector("select");
    const result = root.querySelector(".build-order-result");
    if (selectedId && candidates.some((build) => build.id === selectedId)) select.value = selectedId;
    const update = () => {
      const build = candidates.find((row) => row.id === select.value);
      result.innerHTML = build ? buildDetail(build, evidence, app, catalog.source) : "";
    };
    select.addEventListener("change", update);
    update();
  } catch {
    if (root.isConnected) root.innerHTML = '<p role="status">The local build-order catalog is unavailable.</p>';
  }
}

export async function render({ root, route, app }) {
  root.innerHTML = '<section class="route-head compact"><h1>Build orders</h1></section><section class="panel" id="buildOrderLibrary"></section>';
  await mountBuildOrders(root.querySelector("#buildOrderLibrary"), app, { selectedId: route.query.get("build") });
}
