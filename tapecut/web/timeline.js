import { clock, h } from "./dom.js";
import { t } from "./i18n.js";

export const COLOURS = ["#3b6ea8", "#c96a10", "#3f7f3a", "#b83f41", "#3f8580", "#8a6d00", "#8d5a86", "#7a5c43"];
const MIN_LENGTH = 1; // seconds a segment keeps when a boundary is dragged

export function colourOf(segments, segment) {
  if (!segment.date) return "#777";
  const dates = [...new Set(segments.map((s) => s.date).filter(Boolean))];
  return COLOURS[dates.indexOf(segment.date) % COLOURS.length];
}

/** Segments as labelled blocks. Click to seek; drag a boundary to move it. */
export function createTimeline(duration, { seek, move }) {
  const head = h("div", { className: "head" });
  const bar = h("div", { className: "timeline" });
  const percent = (seconds) => `${seconds / duration * 100}%`;
  const timeAt = (event) => {
    const r = bar.getBoundingClientRect();
    return Math.min(Math.max(0, (event.clientX - r.left) / r.width), 1) * duration;
  };
  bar.addEventListener("click", (event) => {
    if (!event.target.classList.contains("handle")) seek(timeAt(event));
  });

  function place(block, start, end) {
    block.style.left = percent(start);
    block.style.width = percent(end - start);
  }

  function handle(segments, i, blocks, locked) {
    const [before, after] = [segments[i - 1], segments[i]];
    const low = before.start + MIN_LENGTH;
    const high = after.end - MIN_LENGTH;
    let at = after.start;
    let dragging = false;
    const node = h("div", { className: "handle", tabIndex: 0, role: "slider", title: t("boundary"),
      "aria-label": t("boundary"), "data-focus": `handle-${i}` });
    node.style.left = percent(at);
    const show = (value) => {
      at = Math.round(Math.min(Math.max(value, low), high) * 100) / 100;
      node.style.left = percent(at);
      node.setAttribute("aria-valuetext", clock(at));
      place(blocks[i - 1], before.start, at);
      place(blocks[i], at, after.end);
    };
    if (locked || low >= high) return node;
    node.addEventListener("pointerdown", (event) => {
      event.preventDefault();
      dragging = true;
      node.setPointerCapture(event.pointerId);
    });
    node.addEventListener("pointermove", (event) => {
      if (dragging) show(timeAt(event));
    });
    node.addEventListener("pointerup", () => {
      if (!dragging) return;
      dragging = false;
      seek(at);
      if (at !== after.start) move(i, at);
    });
    node.addEventListener("keydown", (event) => {
      const step = { ArrowLeft: -0.5, ArrowRight: 0.5 }[event.key];
      if (!step) return;
      event.preventDefault();
      show(at + step * (event.shiftKey ? 10 : 1));
      seek(at);
      move(i, at);
    });
    return node;
  }

  function draw(segments, locked) {
    const blocks = segments.map((segment) => {
      const block = h("div", { className: "block", title: `${segment.date || t("undated")} ${segment.title ?? ""}` },
        h("span", {}, segment.date || t("undated")));
      block.classList.toggle("skipped", !!segment.skip);
      block.style.backgroundColor = colourOf(segments, segment);
      place(block, segment.start, segment.end);
      return block;
    });
    bar.replaceChildren(...blocks, ...segments.slice(1).map((_, i) => handle(segments, i + 1, blocks, locked)), head);
  }

  return { node: bar, draw, at: (time) => { head.style.left = percent(time); } };
}
