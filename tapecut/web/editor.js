import { api } from "./api.js";
import { calibrator } from "./calibrate.js";
import { clock, h, notify } from "./dom.js";
import { t } from "./i18n.js";
import { createPlayer } from "./player.js";

const COLOURS = ["#4e79a7", "#f28e2b", "#59a14f", "#e15759", "#76b7b2", "#edc948", "#b07aa1", "#9c755f"];
const ACTIVE = ["queued", "running"];

export async function editorView(view, state, id) {
  let tape = await api("GET", `files/${id}`);
  let profiles = state.profiles;
  let jobs = state.jobs.filter((j) => j.tape === id);
  let player;
  let saving = Promise.resolve();
  let closed = false;
  let timer;
  let chosen = tape.profile;

  const stage = h("div");
  const timeline = h("div", { className: "timeline", onclick: (e) => {
    const r = timeline.getBoundingClientRect();
    player.seek((e.clientX - r.left) / r.width * tape.info.duration);
  } });
  const head = h("div", { className: "head" });
  const tools = h("div", { className: "row" });
  const status = h("div");
  const list = h("div", { className: "scroll" });
  view.append(h("h2", {}, tape.name), stage, timeline, tools, status, list);

  const busy = () => jobs.some((j) => j.kind !== "proxy" && ACTIVE.includes(j.status));

  function onTime(time) {
    head.style.left = `${time / tape.info.duration * 100}%`;
    for (const row of list.querySelectorAll("tr[data-start]")) {
      row.classList.toggle("current", time >= +row.dataset.start && time < +row.dataset.end);
    }
  }

  function showPlayer(at = 0) {
    player?.close();
    player = createPlayer(tape, onTime);
    if (player.live) {
      player.video.addEventListener("error", () => notify(t("playbackFailed")));
    }
    const note = tape.direct ? null : h("div", { className: "row muted" },
      t(tape.proxy ? "useProxy" : "converted"),
      !tape.proxy && h("button", { onclick: () => start("proxy") }, t("makeProxy")));
    stage.replaceChildren(h("div", { className: "stage" }, player.video), note ?? "");
    if (at) player.seek(at);
  }

  async function save(segments) {
    tape.segments = segments;
    draw();
    saving = saving.then(async () => {
      tape = await api("PUT", `files/${id}/segments`, { segments: tape.segments });
      draw();
    }).catch((error) => notify(error.message));
    await saving;
  }

  async function start(kind, extra = {}) {
    await saving;
    const job = await api("POST", "jobs", { kind, id, ...extra });
    jobs = [...jobs.filter((j) => j.id !== job.id), job];
    draw();
    poll();
  }

  function cut() {
    const at = Math.round(player.time() * 100) / 100;
    const segments = tape.segments.length ? tape.segments
      : [{ start: 0, end: tape.info.duration, date: "", title: "", place: "", flags: [] }];
    const i = segments.findIndex((s) => at > s.start + 0.5 && at < s.end - 0.5);
    if (i >= 0) save(segments.toSpliced(i, 1, { ...segments[i], end: at }, { ...segments[i], start: at }));
  }

  function merge(i) {
    save(tape.segments.toSpliced(i - 1, 2, { ...tape.segments[i - 1], end: tape.segments[i].end }));
  }

  function field(i, key, extra = {}) {
    return h("input", { type: "text", value: tape.segments[i][key] ?? "", disabled: busy(), ...extra,
      onchange: (e) => save(tape.segments.with(i, { ...tape.segments[i], [key]: e.target.value.trim() })) });
  }

  function placeCell(i) {
    const input = field(i, "place");
    if (!state.settings.geocoding) return h("td", {}, input);
    const results = h("div");
    const search = h("button", { disabled: busy(), onclick: async () => {
      const { places } = await api("GET", `geocode?q=${encodeURIComponent(input.value)}`);
      results.replaceChildren(...places.map((p) => h("button", { onclick: () =>
        save(tape.segments.with(i, { ...tape.segments[i], place: p.name, lat: p.lat, lon: p.lon })) }, p.name)));
    } }, t("search"));
    return h("td", {}, input, search, results);
  }

  function row(segment, i) {
    return h("tr", { "data-start": segment.start, "data-end": segment.end },
      h("td", {}, h("button", { onclick: () => player.seek(segment.start) }, clock(segment.start))),
      h("td", {}, clock(segment.end)),
      h("td", {}, field(i, "date", { size: 10, placeholder: "YYYY-MM-DD" }),
        (segment.flags ?? []).map((f) => h("div", { className: "flag" }, t(f)))),
      h("td", {}, field(i, "title")),
      placeCell(i),
      h("td", {}, h("input", { type: "checkbox", checked: !!segment.skip, disabled: busy(),
        onchange: (e) => save(tape.segments.with(i, { ...segment, skip: e.target.checked })) })),
      h("td", {}, tape.exported?.[i] ? "✓" : "",
        i > 0 && h("button", { title: t("merge"), disabled: busy(), onclick: () => merge(i) }, "⤒")));
  }

  function draw() {
    const dates = [...new Set(tape.segments.map((s) => s.date))];
    timeline.replaceChildren(...tape.segments.map((s) => {
      const block = h("div");
      Object.assign(block.style, {
        left: `${s.start / tape.info.duration * 100}%`,
        width: `${(s.end - s.start) / tape.info.duration * 100}%`,
        background: s.date ? COLOURS[dates.indexOf(s.date) % COLOURS.length] : "#8886",
      });
      return block;
    }), head);

    const select = h("select", { onchange: () => { chosen = select.value; } }, profiles.map((p) => h("option", { value: p.id }, p.name)));
    select.value = profiles.some((p) => p.id === chosen) ? chosen : profiles.at(-1)?.id ?? "";
    tools.replaceChildren(
      h("button", { onclick: showCalibrator }, t("calibrate")),
      h("label", {}, `${t("camcorder")} `, profiles.length ? select : t("noProfile")),
      profiles.length ? h("button", { onclick: async () => {
        await api("DELETE", `profiles/${select.value}`);
        profiles = profiles.filter((p) => p.id !== select.value);
        draw();
      } }, t("forget")) : "",
      h("button", { className: "primary", disabled: busy() || !profiles.length || !state.ocr,
        onclick: () => {
          const typed = tape.segments.some((s) => s.title || s.place);
          if (!typed || confirm(t("overwrite"))) start("detect", { profile: select.value });
        } }, t("detect")),
      h("button", { disabled: busy(), onclick: cut }, t("cut")),
      h("button", { className: "primary", disabled: busy() || !tape.segments.length, onclick: () => start("export") }, t("export")),
      h("button", { disabled: busy() || !tape.exported?.some(Boolean), onclick: async () => {
        await saving;
        const { retagged } = await api("POST", `files/${id}/retag`);
        notify(t("retagged", retagged));
      } }, t("retag")));

    status.replaceChildren(busy() ? h("p", { className: "muted" }, t("working")) : "",
      ...jobs.slice(-3).map((j) => h("div", { className: "row" },
        `${t(`${j.kind}_job`)} : ${t(j.status)}`,
        ACTIVE.includes(j.status) && h("progress", { value: j.progress }),
        ACTIVE.includes(j.status) && h("button", { onclick: () => api("DELETE", `jobs/${j.id}`) }, t("cancel")),
        j.error && h("span", { className: "flag" }, j.error))));

    list.replaceChildren(tape.segments.length ? h("table", {},
      h("tr", {}, ["start", "end", "date", "title", "place", "skip"].map((k) => h("th", {}, t(k))), h("th")),
      tape.segments.map(row)) : "");
    onTime(player.time());
  }

  function showCalibrator() {
    const at = player.time();
    player.close();
    stage.replaceChildren(calibrator(tape, at, (profile) => {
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
        tape = await api("GET", `files/${id}`);
        if (finished.some((j) => j.kind === "proxy")) showPlayer(player.time());
      }
      if (closed) return;
      // redraw rows only when something ended, so that typing is not interrupted
      if (finished.length) draw();
      else for (const bar of status.querySelectorAll("progress")) {
        bar.value = jobs.find((j) => j.status === "running")?.progress ?? bar.value;
      }
      poll();
    }, 1000);
  }

  showPlayer();
  draw();
  poll();
  return () => {
    closed = true;
    clearTimeout(timer);
    player.close();
  };
}
