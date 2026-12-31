// Keep the current route, selection and video frame while the player reads.
const help = document.getElementById("openManual");
const dialog = document.createElement("dialog");
dialog.id = "playerManual";
dialog.setAttribute("aria-labelledby", "manualTitle");
dialog.innerHTML = `
  <header class="manual-bar">
    <h2 id="manualTitle">Player guide</h2>
    <a href="/master-intel/help/SC2-Master-Coach-Guide.pdf" download="SC2-Master-Coach-Guide.pdf">Download PDF</a>
    <button type="button" aria-label="Close help" autofocus>Close <span aria-hidden="true">×</span></button>
  </header>
  <div class="manual-feedback" role="status"></div>
  <div class="manual-layout">
    <nav aria-label="Help topics"></nav>
    <select aria-label="Help topic"></select>
    <div class="manual-page" tabindex="0" role="region" aria-label="Instructions"></div>
  </div>
  <footer><button type="button">← Previous</button><span></span><button type="button">Next →</button></footer>`;
document.body.append(dialog);
const close = dialog.querySelector(".manual-bar button");
const download = dialog.querySelector("a");
const message = dialog.querySelector("[role=status]");
const page = dialog.querySelector(".manual-page");
const nav = dialog.querySelector("nav");
const picker = dialog.querySelector("select");
const [back, next] = dialog.querySelectorAll("footer button");
let topics = [];
let current = 0;
let loading = false;

function select(index) {
  if (!topics[index]) return;
  current = index;
  page.replaceChildren(topics[index]);
  page.scrollTop = 0;
  picker.selectedIndex = index;
  for (const [i,button] of Array.from(nav.children).entries()) {
    button.setAttribute("aria-current", i === index ? "page" : "false");
  }
  nav.children[index].scrollIntoView({block:"nearest"});
  back.disabled = index === 0;
  next.disabled = index === topics.length - 1;
  dialog.querySelector("footer span").textContent = (index + 1) + " / " + topics.length;
  page.setAttribute("aria-label", topics[index].dataset.topic);
}

async function loadTopics() {
  if (topics.length || loading) return;
  loading = true;
  page.textContent = "Opening the local guide…";
  back.disabled = next.disabled = true;
  try {
    const response = await fetch("/master-intel/help/guide.html", {mode:"same-origin"});
    if (!response.ok) throw Error();
    const guide = new DOMParser().parseFromString(await response.text(), "text/html");
    const pages = Array.from(guide.querySelectorAll("article[data-topic]"));
    if (!pages.length) throw Error();
    topics = pages;
    for (const [i,topic] of topics.entries()) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = topic.dataset.topic;
      button.onclick = () => select(i);
      nav.append(button);
      picker.add(new Option(button.textContent, String(i)));
    }
  } catch {
    page.textContent = "The local guide could not open. Try Download PDF or close Help and open it again.";
  } finally {
    loading = false;
  }
}

help.onclick = async () => {
  if (dialog.open) return;
  document.querySelector('.vl [data-play][aria-label="Pause"]')?.click();
  message.textContent = "";
  dialog.showModal();
  await loadTopics();
  if (!dialog.open) return;
  const route = location.hash.split("/")[1]?.split("?")[0];
  const index = topics.findIndex(topic => topic.dataset.routes?.split(" ").includes(route));
  select(index >= 0 ? index : 0);
};
picker.onchange = () => select(picker.selectedIndex);
back.onclick = () => select(current - 1);
next.onclick = () => select(current + 1);
close.onclick = () => dialog.close();
dialog.onclose = () => help.focus({preventScroll:true});

// WebView blocks ordinary downloads. Request write access to one file, only
// from a user click. Browsers that support standard downloads use the link.
download.onclick = async event => {
  const desktop = window.chrome?.webview || window.pywebview;
  if (!desktop) return;
  event.preventDefault();
  message.textContent = "";
  try {
    const handle = await window.showSaveFilePicker({
      suggestedName: download.download,
      types: [{description:"PDF document", accept:{"application/pdf":[".pdf"]}}]
    });
    const response = await fetch(download.href, {mode:"same-origin"});
    if (!response.ok || !response.headers.get("content-type")?.includes("application/pdf")) throw Error();
    const blob = await response.blob();
    if (await blob.slice(0,5).text() !== "%PDF-") throw Error();
    const writer = await handle.createWritable();
    await blob.stream().pipeTo(writer);
    message.textContent = "Saved " + handle.name;
  } catch (error) {
    if (error.name === "AbortError") return;
    message.textContent = "To save a copy, open this local address in your browser while Coach is running. ";
    const field = document.createElement("input");
    field.setAttribute("aria-label","Local PDF address");
    field.readOnly = true;
    field.value = download.href;
    message.append(field);
    field.select();
  }
};
