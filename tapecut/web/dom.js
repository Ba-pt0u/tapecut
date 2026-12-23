/** h("button", {onclick}, "label"): the only way the UI builds elements (no innerHTML). */
export function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key in node) node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

export function clock(seconds) {
  const s = Math.max(0, Math.round(seconds));
  const pad = (n) => String(n).padStart(2, "0");
  return `${Math.floor(s / 3600)}:${pad(Math.floor(s / 60) % 60)}:${pad(s % 60)}`;
}

export function notify(message) {
  const notice = document.getElementById("notice");
  notice.textContent = message || "";
  notice.hidden = !message;
}

/** A date written the way camcorders burn it in: 14.07.1998. */
export function stampText(date) {
  return date.split("-").reverse().join(".");
}

/** A picture of the tape a little after the start of a segment. */
export function thumbUrl(tapeId, segment) {
  const at = Math.min(segment.start + 2, (segment.start + segment.end) / 2);
  return `/api/files/${tapeId}/thumb?t=${at.toFixed(1)}`;
}
