import { api } from "./api.js";
import { calibrator } from "./calibrate.js";
import { h, notify } from "./dom.js";
import { confirmExport } from "./exporting.js";
import { t } from "./i18n.js";
import { ACTIVE, jobRow, updateJobRows } from "./jobs.js";
import { updateTape } from "./library.js";
import { createPlayer } from "./player.js";
import { segmentCards } from "./segments.js";
import { help, listen } from "./shortcuts.js";
import { createTimeline } from "./timeline.js";

const HISTORY = 100; // edits that can be undone

export async function editorView(view, state, id, header) {
  let tape = await api("GET", `files/${id}`);
  let profiles = state.profiles;
  let jobs = state.jobs.filter((j) => j.tape === id);
  let player;
  let saving = Promise.resolve();
  let edits = 0;
  let closed = false;
  let timer;
  let chosen = tape.profile;
  let past = [];
  let future = [];
  let calibration = null;
  let selected = 0;

  const stage = h("div");
  const timeline = createTimeline(id, tape.info.duration, {
    seek: (at) => player.seek(at),
    preview: (at) => player.preview(at),
    move: (i, at) => save(tape.segments.toSpliced(i - 1, 2,
      { ...tape.segments[i - 1], end: at }, { ...tape.segments[i], start: at })),
  });
  const cutButton = h("button", { onclick: () => cut() }, `✂ ${t("cut")}`);
  const suggestions = h("div", { className: "row suggestions" });
  const saved = h("span", { className: "muted saved" });
  const undoButton = h("button", { className: "quiet", onclick: () => undo() }, `↶ ${t("undo")}`);
  const redoButton = h("button", { className: "quiet", onclick: () => redo() }, `↷ ${t("redo")}`);
  const mainAction = h("button", { className: "primary" });
  const menu = h("details", { className: "menu" });
  const hint = h("p", { className: "hint" });
  const status = h("div", { className: "status" });
  const heading = h("h2");
  const list = h("div", { className: "segments" });
  // the editing buttons, on the same line as the playback ones
  const tools = h("div", { className: "tools" }, cutButton, suggestions);
  const shortcuts = help();
  const workspace = h("div", { className: "editor" },
    h("section", { className: "viewer" }, stage),
    h("aside", {}, heading, list),
    h("footer", {}, timeline.node));
  const focus = h("div"); // the calibration screen, instead of the workspace
  view.append(hint, status, workspace, focus);
  header.crumb.replaceChildren("/ ", h("strong", {}, tape.name));
  header.actions.replaceChildren(saved, undoButton, redoButton, menu, mainAction);
  menu.addEventListener("click", (event) => {
    if (event.target.tagName === "BUTTON") menu.open = false;
  });

  const busy = () => jobs.some((j) => !["proxy", "cuts"].includes(j.kind) && ACTIVE.includes(j.status));

  function onTime(time) {
    timeline.at(time);
    const cards = [...list.querySelectorAll(".segment")];
    const now = cards.findIndex((c) => time >= +c.dataset.start && time < +c.dataset.end);
    // only a click opens a row: the list must not move under the pointer
    cards.forEach((card, i) => {
      card.classList.toggle("current", i === now);
      card.classList.toggle("selected", i === selected);
    });
  }

  function select(i) {
    selected = i;
    player.seek(tape.segments[i].start);
    list.querySelectorAll(".segment").forEach((card, n) => card.classList.toggle("selected", n === i));
  }

  function showPlayer(at = 0) {
    player?.close();
    player = createPlayer(tape, onTime);
    player.video.addEventListener("error", () => {
      if (!player.video.getAttribute("src")) return;
      if (tape.direct) { // fall back to the proxy or a live conversion
        const where = player.time();
        tape.direct = false;
        showPlayer(where);
      } else {
        notify(t("playbackFailed"));
      }
    });
    const note = tape.direct ? "" : tape.proxy ? h("span", { className: "muted" }, t("useProxy"))
      : h("button", { title: t("converted"), onclick: () => start("proxy") }, t("makeProxy"));
    player.controls.querySelector(".clock").after(tools, note);
    player.controls.append(shortcuts);
    stage.replaceChildren(player.node);
    if (at) player.seek(at);
  }

  // keepCards: a text field changed, and rebuilding the rows would take the focus away
  async function save(segments, keepCards = false, remember = true) {
    if (remember) {
      past = [...past, tape.segments].slice(-HISTORY);
      future = [];
    }
    tape.segments = segments;
    saved.textContent = t("saving");
    draw(keepCards);
    const edit = ++edits;
    saving = saving.then(async () => {
      const stored = await api("PUT", `files/${id}/segments`, { segments, revision: tape.revision ?? 0 });
      if (edit !== edits) return; // a newer edit is queued: its answer will be shown
      tape = stored;
      updateTape(id);
      saved.textContent = t("saved");
      draw(keepCards);
    }).catch(async (error) => {
      notify(error.message);
      saved.textContent = "";
      await reload(); // show what is really stored
      draw();
    });
    await saving;
  }

  function undo() {
    if (!past.length || busy()) return;
    future.push(tape.segments);
    save(past.pop(), false, false);
  }

  function redo() {
    if (!future.length || busy()) return;
    past.push(tape.segments);
    save(future.pop(), false, false);
  }

  /** Go to the previous (-1) or next (+1) segment. */
  function jump(direction) {
    const now = player.time();
    const starts = tape.segments.map((s) => s.start);
    const at = direction > 0 ? starts.find((s) => s > now + 0.5) : starts.findLast((s) => s < now - 1.5);
    if (at !== undefined) player.seek(at);
  }

  /** Reload the tape; after a new detection the undo history no longer applies. */
  async function reload() {
    const revision = tape.revision;
    tape = await api("GET", `files/${id}`);
    if (tape.revision !== revision) past = [], future = [];
  }

  async function start(kind, extra = {}) {
    await saving;
    const job = await api("POST", "jobs", { kind, id, ...extra });
    jobs = [...jobs.filter((j) => j.id !== job.id), job];
    draw();
    poll();
  }

  function cut() {
    if (busy()) return;
    const at = Math.round(player.time() * 100) / 100;
    const segments = wholeTape();
    const i = segments.findIndex((s) => at > s.start + 0.5 && at < s.end - 0.5);
    if (i >= 0) save(segments.toSpliced(i, 1, { ...segments[i], end: at }, { ...segments[i], start: at }));
  }

  const wholeTape = () => (tape.segments.length ? tape.segments
    : [{ start: 0, end: tape.info.duration, date: "", title: "", place: "", flags: [] }]);

  /** Go to the previous (-1) or next (+1) suggested cut. */
  function jumpCut(direction) {
    const now = player.time();
    const cuts = tape.cuts ?? [];
    const at = direction > 0 ? cuts.find((c) => c > now + 0.6) : cuts.findLast((c) => c < now - 0.6);
    if (at !== undefined) player.seek(at);
  }

  /** Split at every suggestion that leaves at least 30 s on both sides. */
  function cutAll() {
    let segments = wholeTape();
    for (const at of tape.cuts) {
      const i = segments.findIndex((s) => at >= s.start + 30 && at <= s.end - 30);
      if (i >= 0) segments = segments.toSpliced(i, 1, { ...segments[i], end: at }, { ...segments[i], start: at });
    }
    const added = segments.length - wholeTape().length;
    if (added && confirm(t("cutAllConfirm", added))) save(segments);
  }

  function drawSuggestions() {
    const cuts = tape.cuts ?? [];
    timeline.suggest(cuts);
    suggestions.replaceChildren(...(cuts.length ? [
      h("button", { title: t("cutCount", cuts.length), onclick: () => jumpCut(-1) }, t("previousCut")),
      h("button", { title: t("cutCount", cuts.length), onclick: () => jumpCut(1) }, t("nextCut")),
      h("button", { title: t("cutCount", cuts.length), disabled: busy(), onclick: cutAll }, t("cutAll"))] : []));
  }

  function merge(i) {
    selected = i - 1;
    save(tape.segments.toSpliced(i - 1, 2, { ...tape.segments[i - 1], end: tape.segments[i].end }));
  }

  function detect() {
    const profile = profiles.some((p) => p.id === chosen) ? chosen : profiles.at(-1)?.id;
    if (!tape.segments.length || confirm(t("overwrite"))) start("detect", { profile });
  }

  async function exportClips() {
    await saving;
    const [confirmed] = await confirmExport([id]);
    if (confirmed) await start("export", { plan: confirmed.plan });
  }

  /** The one thing to do next, plus everything rarer behind the camcorder menu. */
  function drawActions() {
    const kept = tape.segments.filter((s) => !s.skip);
    let label;
    let action;
    // days cut by hand can be exported without any camcorder
    if (tape.segments.length) [label, action] = [t("exportCountAction", kept.length), exportClips];
    else if (!profiles.length) [label, action] = [t("calibrate"), showCalibrator];
    else [label, action] = [t("detect"), detect];
    mainAction.textContent = label;
    mainAction.onclick = action;
    mainAction.disabled = busy() || (action === detect && !state.ocr)
      || (action === exportClips && (!kept.length || !state.settings.output));

    const picker = h("select", { "data-focus": "profile", onchange: () => { chosen = picker.value; } },
      profiles.map((p) => h("option", { value: p.id }, p.name)));
    picker.value = profiles.some((p) => p.id === chosen) ? chosen : profiles.at(-1)?.id ?? "";
    menu.replaceChildren(h("summary", { className: "btn" }, t("camcorder")),
      h("div", {},
        profiles.length ? h("label", { className: "field-label" }, t("camcorder"), picker) : "",
        h("button", { disabled: busy() || !profiles.length || !state.ocr, onclick: detect }, t("detect")),
        h("button", { onclick: showCalibrator }, t(profiles.length ? "newCamcorder" : "calibrate")),
        profiles.length ? h("button", { onclick: async () => {
          const gone = picker.value;
          await api("DELETE", `profiles/${gone}`);
          profiles = profiles.filter((p) => p.id !== gone);
          draw();
        } }, t("forget")) : "",
        tape.exported?.some(Boolean) ? h("button", { disabled: busy(), onclick: async () => {
          await saving;
          const { retagged } = await api("POST", `files/${id}/retag`);
          notify(t("retagged", retagged));
          updateTape(id);
        } }, t("retag")) : ""));
  }

  function drawHint() {
    const settingsLink = () => h("a", { href: "#settings" }, t("settings"));
    if (!profiles.length && !tape.segments.length) hint.replaceChildren(t("hintCalibrate"));
    else if (tape.segments.length && !state.settings.output) hint.replaceChildren(t("hintOutput"), " ", settingsLink());
    else hint.replaceChildren();
    hint.hidden = !hint.childNodes.length;
  }

  function draw(keepCards = false) {
    // redrawing replaces the fields: keep the one being used focused
    const focused = document.activeElement?.dataset?.focus;
    const scrolled = list.scrollTop;
    selected = Math.min(selected, Math.max(0, tape.segments.length - 1));
    drawActions();
    drawHint();
    undoButton.disabled = busy() || !past.length;
    redoButton.disabled = busy() || !future.length;
    timeline.draw(tape.segments, busy());
    drawSuggestions();
    cutButton.disabled = busy();
    heading.textContent = t("segmentCount", tape.segments.length);
    status.replaceChildren(busy() ? h("p", { className: "muted" }, t("working")) : "",
      ...jobs.filter((j) => ACTIVE.includes(j.status) || j.status === "failed")
        // a search for cuts still waiting its turn is not worth a line
        .filter((j) => j.kind !== "cuts" || j.status !== "queued").slice(-3).map(jobRow));
    const rows = () => segmentCards(tape, {
      locked: busy(), geocoding: state.settings.geocoding, merge, select,
      change: (i, values) => save(tape.segments.with(i, { ...tape.segments[i], ...values }),
        Object.keys(values).every((k) => ["date", "title", "place"].includes(k))),
    });
    if (keepCards) {
      // refresh the headline of each row, leave its form alone
      const fresh = rows();
      list.querySelectorAll(".segment .summary").forEach((node, i) => {
        node.replaceWith(fresh[i].querySelector(".summary"));
      });
    } else {
      list.replaceChildren(...rows());
    }
    list.scrollTop = scrolled;
    if (focused) view.querySelector(`[data-focus="${focused}"]`)?.focus({ preventScroll: true });
    onTime(player.time());
  }

  function showCalibrator() {
    const at = player.time();
    player.close();
    workspace.hidden = header.actions.hidden = true; // one task on the screen
    calibration = calibrator(tape, at, (profile) => {
      if (closed) return; // the answer came after the page was left
      calibration = null;
      focus.replaceChildren();
      workspace.hidden = header.actions.hidden = false;
      if (profile) profiles = [...profiles, profile], chosen = profile.id;
      showPlayer(at);
      draw();
      if (profile && !busy()) detect(); // the reason one calibrates
    });
    focus.replaceChildren(calibration);
    hint.hidden = true;
  }

  async function poll() {
    clearTimeout(timer);
    if (closed || !jobs.some((j) => ACTIVE.includes(j.status))) return;
    timer = setTimeout(async () => {
      const before = jobs.filter((j) => ACTIVE.includes(j.status));
      jobs = (await api("GET", "jobs")).jobs.filter((j) => j.tape === id);
      const finished = before.filter((b) => !jobs.some((j) => j.id === b.id && ACTIVE.includes(j.status)));
      if (finished.length) {
        await reload();
        updateTape(id);
        if (finished.some((j) => j.kind === "proxy") && !calibration) showPlayer(player.time());
      }
      if (closed) return;
      // redraw rows only when something ended, so that typing is not interrupted
      // a job that just started may not have its line yet
      const unseen = jobs.some((j) => j.status === "running" && !status.querySelector(`[data-job="${j.id}"]`));
      if (finished.length) draw(finished.every((j) => j.kind === "cuts")); // leave the fields alone
      else if (unseen) draw(true);
      else updateJobRows(status, jobs);
      poll();
    }, 1000);
  }

  showPlayer();
  draw();
  poll();
  // once per tape, behind whatever else is running
  if (!tape.cuts) start("cuts"); // a failed search is tried again on the next visit
  const unlisten = listen({
    toggle: () => !calibration && player.toggle(),
    seekBy: (step) => (calibration ? false : player.seek(player.time() + step)),
    segment: (direction) => (calibration || !tape.segments.length ? false : jump(direction)),
    cut: () => (calibration ? false : cut()),
    suggestion: (direction) => (calibration || !tape.cuts?.length ? false : jumpCut(direction)),
    undo: () => (calibration ? false : undo()),
    redo: () => (calibration ? false : redo()),
  });
  return () => {
    unlisten();
    closed = true;
    clearTimeout(timer);
    player.close();
  };
}
