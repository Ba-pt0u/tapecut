import { api } from "./api.js";
import { clock, h, notify } from "./dom.js";
import { confirmExport } from "./exporting.js";
import { t } from "./i18n.js";
import { ACTIVE, jobRow, updateJobRows } from "./jobs.js";
import { pickFolder } from "./settings.js";
import { filmStrip } from "./strip.js";

/** What the tape needs next. */
function progressOf(file) {
  if (!file.segments) return file.analysed ? "statusEmpty" : "statusNew";
  if (!file.kept) return "statusSkipped";
  return file.done === file.kept ? "statusExported" : "statusReview";
}

const FILTERS = {
  filterAll: () => true,
  filterTodo: (f) => !f.id || ["statusNew", "statusEmpty", "statusReview"].includes(progressOf(f)),
  filterDone: (f) => !!f.id && progressOf(f) === "statusExported",
};

/** First start: the two folders, and nothing else to think about. */
function firstStart(settings) {
  const choose = async (key) => {
    const path = await pickFolder(key === "output" ? settings.output : "");
    if (!path) return;
    const change = key === "output" ? { output: path } : { sources: [...new Set([...settings.sources, path])] };
    await api("PUT", "settings", change);
    dispatchEvent(new Event("tapecut:reload"));
  };
  const row = (label, value, key) => h("div", {},
    h("p", { className: "field-label" }, t(label)),
    h("div", { className: "line" }, h("span", { className: `input${value ? "" : " muted"}` }, value || t("noFolder")),
      h("button", { className: key, onclick: () => choose(key) }, t("choose"))));
  return h("section", { className: "welcome" },
    h("h1", {}, t("promise")),
    h("p", { className: "muted" }, t("promiseDetail")),
    h("div", { className: "panel" },
      row("whereTapes", settings.sources.join(", "), "sources"),
      row("whereClips", settings.output, "output")));
}

export async function filesView(view, state, header) {
  const { sources, output } = state.settings;
  if (!sources.length || !output) {
    view.append(firstStart(state.settings));
    return undefined;
  }
  let files = [];
  let jobs = state.jobs;
  let timer;
  let closed = false;
  let filter = "filterAll";
  const selected = new Set();
  const profiles = state.profiles;

  const scanButton = h("button", { onclick: scan }, t("scan"));
  header.actions.replaceChildren(scanButton);
  const heading = h("h1");
  const filters = h("div", { className: "filters" });
  const all = h("input", { type: "checkbox", disabled: true, onchange: () => {
    selected.clear();
    if (all.checked) files.filter(FILTERS[filter]).forEach((f) => f.id && selected.add(f.id));
    draw();
  } });
  const camcorder = h("select", { "aria-label": t("camcorder") },
    profiles.map((p) => h("option", { value: p.id }, p.name)));
  camcorder.value = profiles.at(-1)?.id ?? "";
  const detect = h("button", { onclick: () => batch("detect") });
  const exportButton = h("button", { onclick: () => batch("export") });
  const list = h("div", { className: "tapes" });
  view.append(h("div", { className: "library" },
    h("div", { className: "row" }, heading, h("span", { className: "grow" }), filters),
    h("div", { className: "row batch" }, h("label", { className: "toggle" }, all, ` ${t("selectAll")}`),
      profiles.length ? camcorder : "", detect, exportButton),
    list));

  const activeJob = (id) => jobs.findLast((j) => j.tape === id && ACTIVE.includes(j.status));
  // a proxy being made does not prevent detecting or exporting
  const working = (id) => jobs.some((j) => j.tape === id && j.kind !== "proxy" && ACTIVE.includes(j.status));
  const chosen = () => files.filter((f) => selected.has(f.id) && !working(f.id));
  const eligible = {
    detect: () => (profiles.length && state.ocr ? chosen() : []),
    export: () => chosen().filter((f) => f.kept > f.done),
  };
  const profileFor = (file) => (profiles.some((p) => p.id === file.profile) ? file.profile : camcorder.value);

  async function queue(kind, requests) {
    try {
      for (const request of requests) {
        await api("POST", "jobs", { kind, ...request });
        selected.delete(request.id); // so that trying again does not queue it twice
      }
    } finally { // show what was queued, even if a later request failed
      jobs = (await api("GET", "jobs")).jobs;
      draw();
      poll();
    }
  }

  async function batch(kind) {
    const tapes = eligible[kind]();
    if (kind === "detect" && tapes.some((f) => f.segments) && !confirm(t("overwriteBatch"))) return;
    await queue(kind, kind === "export" ? await confirmExport(tapes.map((f) => f.id))
      : tapes.map((f) => ({ id: f.id, profile: profileFor(f) })));
  }

  /** The one next step of a tape. */
  function action(file) {
    const open = () => { location.hash = `#tape/${file.id}`; };
    const status = progressOf(file);
    if (working(file.id)) return h("button", { onclick: open }, t("open"));
    if (status === "statusReview") return h("button", { className: "primary", onclick: open }, t("review"));
    if (status === "statusNew" && profiles.length && state.ocr) {
      return h("button", { onclick: () => queue("detect", [{ id: file.id, profile: profileFor(file) }]) }, t("detect"));
    }
    return h("button", { onclick: open }, t("open"));
  }

  function card(file) {
    if (!file.id) {
      return h("article", { className: "tape" }, h("span", {}),
        h("div", {}, h("h2", {}, file.name), h("p", { className: "flag" }, file.error)));
    }
    const job = activeJob(file.id) ?? jobs.findLast((j) => j.tape === file.id && j.status === "failed");
    const details = [clock(file.info.duration),
      file.segments && t("segmentCount", file.segments),
      file.done && t("exportCount", file.done, file.kept)].filter(Boolean).join(" · ");
    const status = progressOf(file);
    return h("article", { className: "tape" },
      h("input", { type: "checkbox", checked: selected.has(file.id), "aria-label": `${t("select")} ${file.name}`,
        "data-focus": file.id, onchange: (e) => {
          if (e.target.checked) selected.add(file.id);
          else selected.delete(file.id);
          drawToolbar();
        } }),
      h("div", {},
        h("h2", {}, h("a", { className: "name", href: `#tape/${file.id}` }, file.name)),
        h("p", { className: "muted" }, details),
        h("span", { className: `badge ${status}` }, t(status))),
      h("div", {}, h("a", { href: `#tape/${file.id}`, tabIndex: -1, "aria-hidden": "true" }, filmStrip(file)),
        job && jobRow(job)),
      action(file));
  }

  function drawToolbar() {
    for (const [button, kind] of [[detect, "detect"], [exportButton, "export"]]) {
      const count = eligible[kind]().length;
      button.textContent = `${t(kind)}${count ? ` (${count})` : ""}`;
      button.disabled = !count;
    }
    const shown = files.filter(FILTERS[filter]).filter((f) => f.id);
    all.disabled = !shown.length;
    all.checked = shown.length > 0 && shown.every((f) => selected.has(f.id));
  }

  function draw() {
    const focused = document.activeElement?.dataset?.focus;
    heading.textContent = t("tapeCount", files.length);
    filters.replaceChildren(...Object.entries(FILTERS).map(([key, keep]) => h("button", {
      className: key === filter ? "primary" : "", "aria-pressed": String(key === filter), "data-focus": key,
      onclick: () => {
        filter = key;
        selected.clear();
        draw();
      } }, t(key, files.filter(keep).length))));
    const shown = files.filter(FILTERS[filter]);
    list.replaceChildren(...(shown.length ? shown.map(card)
      : [h("p", { className: "muted" }, t(files.length ? "nothingHere" : "noFiles"))]));
    drawToolbar();
    if (focused) view.querySelector(`[data-focus="${focused}"]`)?.focus({ preventScroll: true });
  }

  let scans = 0;
  async function scan() {
    const mine = ++scans;
    scanButton.disabled = true;
    try {
      const found = await api("POST", "scan");
      if (closed || mine !== scans) return; // a newer scan will answer
      files = found.files;
      draw();
    } finally {
      scanButton.disabled = false;
    }
  }

  function poll() {
    clearTimeout(timer);
    if (closed || !jobs.some((j) => ACTIVE.includes(j.status))) return;
    timer = setTimeout(async () => {
      const before = jobs.filter((j) => ACTIVE.includes(j.status)).map((j) => `${j.id}${j.status}`);
      try {
        jobs = (await api("GET", "jobs")).jobs;
        const after = jobs.filter((j) => ACTIVE.includes(j.status)).map((j) => `${j.id}${j.status}`);
        if (closed) return;
        if (before.join() !== after.join()) await scan();
        else updateJobRows(list, jobs);
      } catch (error) {
        notify(error.message);
      }
      poll();
    }, 1000);
  }

  await scan();
  poll();
  return () => {
    closed = true;
    clearTimeout(timer);
  };
}
