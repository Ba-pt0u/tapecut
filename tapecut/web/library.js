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

function draw() {
  const found = (tapes ?? []).filter((f) => f.id);
  // tapes with the same file name are told apart by their folder
  const twice = (name) => found.filter((f) => f.name === name).length > 1;
  const folder = (file) => file.source.split(/[\\/]/).at(-2);
  panel.replaceChildren(h("h2", {}, t("files")), ...found
    .toSorted((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true })).map((file) => {
    const link = h("a", { href: `#tape/${file.id}`, onclick: () => narrow.matches && open(false) },
      h("strong", {}, twice(file.name) ? `${folder(file)} / ${file.name}` : file.name),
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
