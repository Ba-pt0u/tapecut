import { h, stampText, thumbUrl } from "./dom.js";
import { t } from "./i18n.js";

// pictures are only asked for once their piece of film is on screen
const visible = new IntersectionObserver((entries) => {
  for (const { isIntersecting, target } of entries) {
    if (!isIntersecting) continue;
    target.style.backgroundImage = `url("${target.dataset.picture}")`;
    visible.unobserve(target);
  }
}, { rootMargin: "200px" });

/** One piece of a film strip: pictures of the tape, its date set like a camcorder stamp. */
export function clipBlock(tapeId, segment) {
  const block = h("div", { className: "clip", title: segment.date || t("undated") },
    segment.date ? h("span", { className: "stamp" }, stampText(segment.date)) : "");
  block.dataset.picture = thumbUrl(tapeId, segment);
  visible.observe(block);
  block.classList.toggle("skipped", !!segment.skip);
  return block;
}

/** The days of a tape at a glance; hatched while nothing is known. */
export function filmStrip(file) {
  const blocks = file.clips.map((clip) => {
    const block = clipBlock(file.id, clip);
    block.style.flex = `${clip.end - clip.start} 1 0`;
    return block;
  });
  return h("div", { className: "strip" }, blocks.length ? blocks : h("div", { className: "clip blank" }));
}
