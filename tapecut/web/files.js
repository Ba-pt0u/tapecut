import { api } from "./api.js";
import { clock, h, notify } from "./dom.js";
import { t } from "./i18n.js";
import { ACTIVE, jobRow, updateJobRows } from "./jobs.js";

/** What the tape needs next. */
function progressOf(file) {
  if (!file.segments) return file.analysed ? "statusEmpty" : "statusNew";
  if (!file.kept) return "statusSkipped";
  return file.done === file.kept ? "statusExported" : "statusReview";
}

/** Shown until folders are chosen: the three things to do, in order. */
function welcome(settings) {
  const folders = settings.sources.length > 0 && !!settings.output;
  return h("section", { className: "welcome" },
    h("h2", {}, t("welcome")),
    h("ol", {},
      h("li", { className: folders ? "done" : "" }, h("a", { href: "#settings" }, t("welcomeFolders"))),
      h("li", {}, t("welcomeCalibrate")),
      h("li", {}, t("welcomeExport"))));
}

export async function filesView(view, state) {
  let files = [];
  let jobs = state.jobs;
  let timer;
  let closed = false;
  const selected = new Set();
  const profiles = state.profiles;

  const scanButton = h("button", { onclick: scan }, t("scan"));
  const all = h("input", { type: "checkbox", disabled: true, onchange: () => {
    selected.clear();
    if (all.checked) files.forEach((f) => f.id && selected.add(f.id));
    draw();
  } });
  const camcorder = h("select", { "aria-label": t("camcorder") },
    profiles.map((p) => h("option", { value: p.id }, p.name)));
  camcorder.value = profiles.at(-1)?.id ?? "";
  const detect = h("button", { onclick: () => batch("detect") });
  const exportButton = h("button", { onclick: () => batch("export") });
  const toolbar = h("div", { className: "row" }, scanButton,
    h("label", {}, all, ` ${t("selectAll")}`), profiles.length ? camcorder : "", detect, exportButton);
  const list = h("div", { className: "tapes" });
  const { sources, output } = state.settings;
  view.append(!sources.length || !output ? welcome(state.settings) : "", toolbar, list);

  const activeJob = (id) => jobs.findLast((j) => j.tape === id && ACTIVE.includes(j.status));
  // a proxy being made does not prevent detecting or exporting
  const chosen = () => files.filter((f) => selected.has(f.id)
    && !jobs.some((j) => j.tape === f.id && j.kind !== "proxy" && ACTIVE.includes(j.status)));
  const eligible = {
    detect: () => (profiles.length && state.ocr ? chosen() : []),
    export: () => (output ? chosen().filter((f) => f.kept > f.done) : []),
  };

  async function batch(kind) {
    const tapes = eligible[kind]();
    if (kind === "detect" && tapes.some((f) => f.segments) && !confirm(t("overwriteBatch"))) return;
    try {
      for (const file of tapes) {
        const known = profiles.some((p) => p.id === file.profile);
        await api("POST", "jobs", { kind, id: file.id,
          ...(kind === "detect" && { profile: known ? file.profile : camcorder.value }) });
        selected.delete(file.id); // so that trying again does not queue it twice
      }
    } finally { // show what was queued, even if a later request failed
      jobs = (await api("GET", "jobs")).jobs;
      draw();
      poll();
    }
  }

  function card(file) {
    const job = activeJob(file.id) ?? jobs.findLast((j) => j.tape === file.id && j.status === "failed");
    if (!file.id) {
      return h("article", { className: "tape" }, h("span", {}), h("span", {}),
        h("div", {}, h("strong", {}, file.name), h("div", { className: "flag" }, file.error)));
    }
    const status = progressOf(file);
    const at = Math.min(60, file.info.duration / 10);
    const details = [clock(file.info.duration),
      file.segments && t("segmentCount", file.segments),
      file.done && t("exportCount", file.done, file.kept)].filter(Boolean).join(" · ");
    return h("article", { className: "tape" },
      h("input", { type: "checkbox", checked: selected.has(file.id), "aria-label": `${t("select")} ${file.name}`,
        "data-focus": file.id, onchange: (e) => {
          if (e.target.checked) selected.add(file.id);
          else selected.delete(file.id);
          drawToolbar();
        } }),
      h("a", { className: "thumb", href: `#tape/${file.id}`, tabIndex: -1, "aria-hidden": "true" },
        h("img", { src: `/api/files/${file.id}/thumb?t=${at.toFixed(1)}`, alt: "", loading: "lazy" })),
      h("div", {},
        h("a", { className: "name", href: `#tape/${file.id}` }, file.name), " ",
        h("span", { className: `badge ${status}` }, t(status)),
        h("div", { className: "muted" }, details),
        job && jobRow(job)));
  }

  function drawToolbar() {
    for (const [button, kind] of [[detect, "detect"], [exportButton, "export"]]) {
      const count = eligible[kind]().length;
      button.textContent = `${t(kind)}${count ? ` (${count})` : ""}`;
      button.disabled = !count;
    }
    all.disabled = !files.some((f) => f.id);
    all.checked = selected.size > 0 && files.every((f) => !f.id || selected.has(f.id));
  }

  function draw() {
    const focused = document.activeElement?.dataset?.focus;
    toolbar.hidden = !files.length && !sources.length;
    list.replaceChildren(...(files.length ? files.map(card)
      : sources.length ? [h("p", {}, t("noFiles"))] : []));
    drawToolbar();
    if (focused) list.querySelector(`[data-focus="${focused}"]`)?.focus({ preventScroll: true });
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
