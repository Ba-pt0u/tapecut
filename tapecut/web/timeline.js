import { clock, h } from "./dom.js";
import { t } from "./i18n.js";
import { clipBlock } from "./strip.js";

const MIN_LENGTH = 1; // seconds a segment keeps when a boundary is dragged

/** The tape as a film strip. Click to seek; drag a boundary to move it. */
export function createTimeline(tapeId, duration, { seek, move }) {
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
      const block = clipBlock(tapeId, segment);
      place(block, segment.start, segment.end);
      return block;
    });
    if (!blocks.length) {
      blocks.push(h("div", { className: "clip blank" }));
      place(blocks[0], 0, duration);
    }
    bar.replaceChildren(...blocks, ...segments.slice(1).map((_, i) => handle(segments, i + 1, blocks, locked)), head);
  }

  return { node: bar, draw, at: (time) => { head.style.left = percent(time); } };
}
