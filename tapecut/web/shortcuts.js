import { h } from "./dom.js";
import { t } from "./i18n.js";

const KEYS = [["Space", "play"], ["← →", "shortSeek"], ["Shift + ← →", "longSeek"], ["↑ ↓", "shortSegment"],
  ["N / P", "shortCuts"], ["C", "cut"], ["Ctrl/⌘ + Z", "undo"], ["Ctrl/⌘ + Shift + Z", "redo"]];

/** Keys of the editor. `actions` returns false when a key should keep its usual meaning. */
export function listen(actions) {
  function onKey(event) {
    // fields keep their own keys (and their own undo); a boundary handle takes the arrows
    if (event.defaultPrevented || event.altKey || event.target.closest?.("input, textarea, select, dialog")) return;
    const command = event.ctrlKey || event.metaKey;
    const key = event.key.length === 1 ? event.key.toLowerCase() : event.key;
    let action;
    if (command) {
      if (key === "z") action = event.shiftKey ? actions.redo : actions.undo;
      else if (key === "y") action = actions.redo;
    } else if (key === " ") {
      if (event.target.closest?.("button, a, summary")) return;
      action = actions.toggle;
    } else if (key === "ArrowLeft" || key === "ArrowRight") {
      const step = (event.shiftKey ? 30 : 5) * (key === "ArrowLeft" ? -1 : 1);
      action = () => actions.seekBy(step);
    } else if (key === "ArrowUp" || key === "ArrowDown") {
      action = () => actions.segment(key === "ArrowUp" ? -1 : 1);
    } else if (key === "n" || key === "p") {
      action = () => actions.suggestion(key === "p" ? -1 : 1);
    } else if (key === "c") {
      action = actions.cut;
    }
    if (action && action() !== false) event.preventDefault();
  }
  document.addEventListener("keydown", onKey);
  return () => document.removeEventListener("keydown", onKey);
}

export function help() {
  return h("details", { className: "shortcuts menu" }, h("summary", { className: "btn", title: t("shortcuts"), "aria-label": t("shortcuts") }, "⌨"),
    h("dl", {}, KEYS.flatMap(([keys, label]) => [h("dt", {}, h("kbd", {}, keys)), h("dd", {}, t(label))])));
}
