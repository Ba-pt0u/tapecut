import { clock, h } from "./dom.js";
import { t } from "./i18n.js";
import { clipBlock } from "./strip.js";

const MIN_LENGTH = 1; // seconds a segment keeps when a boundary is dragged

/** The tape as a film strip. Click, drag or wheel to move; drag a boundary to move it. */
export function createTimeline(tapeId, duration, { seek, preview, move }) {
  const head = h("div", { className: "head" });
  const bar = h("div", { className: "timeline" });
  const percent = (seconds) => `${seconds / duration * 100}%`;
  const timeAt = (event) => {
    const r = bar.getBoundingClientRect();
    return Math.min(Math.max(0, (event.clientX - r.left) / r.width), 1) * duration;
  };
  let at = 0; // where the playhead is
  let scrubbing = false;
  let idle;
  bar.addEventListener("pointerdown", (event) => {
    if (event.button || event.target.classList.contains("handle")) return;
    event.preventDefault();
    scrubbing = true;
    bar.setPointerCapture(event.pointerId);
    preview(timeAt(event));
  });
  bar.addEventListener("pointermove", (event) => { if (scrubbing) preview(timeAt(event)); });
  bar.addEventListener("pointerup", (event) => {
    if (!scrubbing) return;
    scrubbing = false;
    seek(timeAt(event));
  });
  bar.addEventListener("pointercancel", () => {
    if (scrubbing) seek(at);
    scrubbing = false;
  });
  bar.addEventListener("wheel", (event) => {
    event.preventDefault();
    const step = Math.sign(event.deltaY || event.deltaX) * (event.shiftKey ? 30 : 2);
    preview(at + step);
    clearTimeout(idle);
    idle = setTimeout(() => seek(at), 250);
  }, { passive: false });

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

  // where the picture changes abruptly: likely places to cut
  const marks = h("div", { className: "marks" });
  const suggest = (cuts) => marks.replaceChildren(...cuts.map((time) => {
    const mark = h("div", { className: "mark" });
    mark.style.left = percent(time);
    return mark;
  }));

  // a picture and the time under the pointer, one request at a time
  const picture = h("img", { alt: "" });
  const label = h("span");
  const tip = h("div", { className: "tip", hidden: true }, picture, label);
  let loading = false;
  let wanted = null;
  const load = () => {
    if (loading || wanted === null) return;
    loading = true;
    picture.src = `/api/files/${tapeId}/thumb?t=${wanted}`;
    wanted = null;
  };
  for (const event of ["load", "error"]) picture.addEventListener(event, () => { loading = false; load(); });
  bar.addEventListener("pointermove", (event) => {
    const under = timeAt(event);
    tip.hidden = false;
    tip.style.left = `clamp(5rem, ${percent(under)}, calc(100% - 5rem))`;
    label.textContent = clock(under);
    wanted = Math.floor(under / 2) * 2;
    load();
  });
  bar.addEventListener("pointerleave", () => { tip.hidden = true; });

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
    bar.replaceChildren(...blocks, ...segments.slice(1).map((_, i) => handle(segments, i + 1, blocks, locked)), marks, head, tip);
  }

  return { node: bar, draw, suggest, at: (time) => { at = time; head.style.left = percent(time); } };
}
