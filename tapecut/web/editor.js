import { api } from "./api.js";
import { calibrator } from "./calibrate.js";
import { h, notify } from "./dom.js";
import { t } from "./i18n.js";
import { ACTIVE, jobRow, updateJobRows } from "./jobs.js";
import { createPlayer } from "./player.js";
import { segmentCards } from "./segments.js";
import { help, listen } from "./shortcuts.js";
import { colourOf, createTimeline } from "./timeline.js";

const HISTORY = 100; // edits that can be undone

export async function editorView(view, state, id) {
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
  let calibrating = false;

  const stage = h("div");
  const timeline = createTimeline(tape.info.duration, {
    seek: (at) => player.seek(at),
    move: (i, at) => save(tape.segments.toSpliced(i - 1, 2,
      { ...tape.segments[i - 1], end: at }, { ...tape.segments[i], start: at })),
  });
  const cutButton = h("button", { onclick: () => cut() }, `✂ ${t("cut")}`);
  const undoButton = h("button", { onclick: () => undo() }, `↶ ${t("undo")}`);
  const redoButton = h("button", { onclick: () => redo() }, `↷ ${t("redo")}`);
  const steps = h("div", { className: "steps" });
  const hint = h("p", { className: "hint" });
  const status = h("div");
  const list = h("div", { className: "segments" });
  view.append(h("h2", {}, tape.name), steps, hint, status,
    h("div", { className: "editor" },
      h("div", { className: "viewer" }, stage, timeline.node, h("div", { className: "row" }, cutButton, undoButton, redoButton), help()),
      list));

  const busy = () => jobs.some((j) => j.kind !== "proxy" && ACTIVE.includes(j.status));

  function onTime(time) {
    timeline.at(time);
    for (const card of list.querySelectorAll(".segment")) {
      card.classList.toggle("current", time >= +card.dataset.start && time < +card.dataset.end);
    }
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
    const note = tape.direct ? null : h("div", { className: "row muted" },
      t(tape.proxy ? "useProxy" : "converted"),
      !tape.proxy && h("button", { onclick: () => start("proxy") }, t("makeProxy")));
    stage.replaceChildren(player.node, note ?? "");
    if (at) player.seek(at);
  }

  // keepCards: a text field changed, and rebuilding the cards would take the focus away
  async function save(segments, keepCards = false, remember = true) {
    if (remember) {
      past = [...past, tape.segments].slice(-HISTORY);
      future = [];
    }
    tape.segments = segments;
    draw(keepCards);
    const edit = ++edits;
    saving = saving.then(async () => {
      const saved = await api("PUT", `files/${id}/segments`, { segments, revision: tape.revision ?? 0 });
      if (edit !== edits) return; // a newer edit is queued: its answer will be shown
      tape = saved;
      draw(keepCards);
    }).catch(async (error) => {
      notify(error.message);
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
    const segments = tape.segments.length ? tape.segments
      : [{ start: 0, end: tape.info.duration, date: "", title: "", place: "", flags: [] }];
    const i = segments.findIndex((s) => at > s.start + 0.5 && at < s.end - 0.5);
    if (i >= 0) save(segments.toSpliced(i, 1, { ...segments[i], end: at }, { ...segments[i], start: at }));
  }

  function merge(i) {
    save(tape.segments.toSpliced(i - 1, 2, { ...tape.segments[i - 1], end: tape.segments[i].end }));
  }

  function drawSteps() {
    const select = h("select", { "aria-label": t("camcorder"), "data-focus": "profile",
      onchange: () => { chosen = select.value; } }, profiles.map((p) => h("option", { value: p.id }, p.name)));
    select.value = profiles.some((p) => p.id === chosen) ? chosen : profiles.at(-1)?.id ?? "";
    const exported = !!tape.exported?.some(Boolean);
    const current = !profiles.length ? 1 : !tape.segments.length ? 2 : 3;
    const step = (number, done, ...content) => h("section",
      { className: `step${number === current ? " current" : ""}${done ? " done" : ""}` },
      h("h3", {}, t(`step${number}`), done ? " ✓" : ""), h("div", { className: "row" }, content));
    const main = (number) => (number === current ? "primary" : "");

    steps.replaceChildren(
      step(1, profiles.length > 0,
        profiles.length ? select : "",
        h("button", { className: main(1), onclick: showCalibrator },
          t(profiles.length ? "newCamcorder" : "calibrate")),
        profiles.length ? h("button", { onclick: async () => {
          const gone = select.value;
          await api("DELETE", `profiles/${gone}`);
          profiles = profiles.filter((p) => p.id !== gone);
          draw();
        } }, t("forget")) : ""),
      step(2, tape.analysed,
        h("button", { className: main(2), disabled: busy() || !profiles.length || !state.ocr,
          onclick: () => {
            const typed = tape.segments.some((s) => s.title || s.place);
            if (!typed || confirm(t("overwrite"))) start("detect", { profile: select.value });
          } }, t("detect"))),
      step(3, tape.segments.length > 0 && tape.segments.every((s, i) => s.skip || tape.exported?.[i]),
        h("button", { className: main(3), disabled: busy() || !tape.segments.length,
          onclick: () => start("export") }, t("export")),
        exported ? h("button", { disabled: busy(), onclick: async () => {
          await saving;
          const { retagged } = await api("POST", `files/${id}/retag`);
          notify(t("retagged", retagged));
        } }, t("retag")) : ""));
  }

  function drawHint() {
    const settingsLink = () => h("a", { href: "#settings" }, t("settings"));
    if (!profiles.length) hint.replaceChildren(t("hintCalibrate"));
    else if (tape.segments.length && !state.settings.output) hint.replaceChildren(t("hintOutput"), " ", settingsLink());
    else hint.replaceChildren();
    hint.hidden = !hint.childNodes.length;
  }

  function draw(keepCards = false) {
    // redrawing replaces the fields: keep the one being used focused
    const focused = document.activeElement?.dataset?.focus;
    const scrolled = list.scrollTop;
    drawSteps();
    drawHint();
    undoButton.disabled = busy() || !past.length;
    redoButton.disabled = busy() || !future.length;
    timeline.draw(tape.segments, busy());
    cutButton.disabled = busy();
    status.replaceChildren(busy() ? h("p", { className: "muted" }, t("working")) : "",
      ...jobs.slice(-3).map(jobRow));
    if (keepCards) {
      list.querySelectorAll(".segment").forEach((card, i) => {
        card.style.borderLeftColor = colourOf(tape.segments, tape.segments[i]);
      });
    } else {
      list.replaceChildren(...segmentCards(tape, {
        locked: busy(), geocoding: state.settings.geocoding, merge,
        seek: (at) => player.seek(at),
        change: (i, values) => save(tape.segments.with(i, { ...tape.segments[i], ...values }),
          Object.keys(values).every((k) => ["date", "title", "place"].includes(k))),
      }));
    }
    list.scrollTop = scrolled;
    if (focused) view.querySelector(`[data-focus="${focused}"]`)?.focus({ preventScroll: true });
    onTime(player.time());
  }

  function showCalibrator() {
    const at = player.time();
    player.close();
    calibrating = true;
    stage.replaceChildren(calibrator(tape, at, (profile) => {
      calibrating = false;
      if (profile) profiles = [...profiles, profile], chosen = profile.id;
      showPlayer(at);
      draw();
    }));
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
        if (finished.some((j) => j.kind === "proxy")) showPlayer(player.time());
      }
      if (closed) return;
      // redraw rows only when something ended, so that typing is not interrupted
      if (finished.length) draw();
      else updateJobRows(status, jobs);
      poll();
    }, 1000);
  }

  showPlayer();
  draw();
  poll();
  const unlisten = listen({
    toggle: () => !calibrating && player.toggle(),
    seekBy: (step) => (calibrating ? false : player.seek(player.time() + step)),
    segment: (direction) => (calibrating || !tape.segments.length ? false : jump(direction)),
    cut: () => (calibrating ? false : cut()),
    undo: () => (calibrating ? false : undo()),
    redo: () => (calibrating ? false : redo()),
  });
  return () => {
    unlisten();
    closed = true;
    clearTimeout(timer);
    player.close();
  };
}
