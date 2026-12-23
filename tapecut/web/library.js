import { api } from "./api.js";
import { h } from "./dom.js";
import { t } from "./i18n.js";
import { progressOf } from "./status.js";

const KEY = "tapecut.library"; // "closed" once folded away
const panel = document.getElementById("library");
const toggle = document.getElementById("menu");
const narrow = matchMedia("(max-width: 68rem)");
let tapes = null;
let current = "";

function open(wanted) {
  document.body.classList.toggle("folded", !wanted);
  toggle.setAttribute("aria-expanded", String(wanted));
}

toggle.addEventListener("click", () => {
  const wanted = document.body.classList.contains("folded");
  open(wanted);
  if (!narrow.matches) localStorage.setItem(KEY, wanted ? "open" : "closed");
});
// over the page on a narrow window, so folded there until asked for
const preferred = () => open(!narrow.matches && localStorage.getItem(KEY) !== "closed");
narrow.addEventListener("change", preferred);
preferred();

/** The file name, with as many parent folders as it takes to tell namesakes apart. */
function labels(files) {
  const namesakes = new Map();
  for (const file of files) {
    if (!namesakes.has(file.name)) namesakes.set(file.name, []);
    namesakes.get(file.name).push(file);
  }
  const out = new Map();
  for (const group of namesakes.values()) {
    const paths = group.map((f) => f.source.split(/[\\/]/).filter(Boolean));
    group.forEach((file, i) => {
      let depth = 1;
      const tail = (path) => path.slice(-depth).join(" / ");
      while (depth < paths[i].length && paths.some((other, j) => j !== i && tail(other) === tail(paths[i]))) depth += 1;
      out.set(file, tail(paths[i]));
    });
  }
  return out;
}

function draw() {
  const found = (tapes ?? []).filter((f) => f.id);
  const name = labels(found);
  panel.replaceChildren(h("h2", {}, t("files")), ...found
    .toSorted((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true })).map((file) => {
    const link = h("a", { href: `#tape/${file.id}`, onclick: () => narrow.matches && open(false) },
      h("strong", {}, name.get(file)),
      h("span", { className: "muted" }, t(progressOf(file))));
    if (file.id === current) link.setAttribute("aria-current", "page");
    return link;
  }));
}

/** The tape list found by the last scan. */
export function setTapes(files) {
  tapes = files;
  draw();
}

/** One tape changed (edit, detection, export): show its new state. */
export async function updateTape(id) {
  if (!tapes) return;
  const fresh = await api("GET", `files/${id}/summary`);
  tapes = tapes.map((f) => (f.id === id ? fresh : f));
  draw();
}

/** Called on each page: highlights the open tape, scans once if nothing did yet. */
export async function showLibrary(id, settings) {
  const configured = settings.sources.length > 0 && !!settings.output;
  panel.hidden = toggle.hidden = !configured;
  toggle.title = t("files");
  toggle.setAttribute("aria-label", t("files"));
  current = id;
  if (!configured) return;
  if (tapes === null && id) setTapes((await api("POST", "scan")).files);
  else draw();
}
