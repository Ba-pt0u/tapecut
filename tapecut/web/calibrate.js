import { api } from "./api.js";
import { clock, h, notify } from "./dom.js";
import { t } from "./i18n.js";

const STEP = 10; // seconds between two candidate pictures

/** A screen of its own: pick a picture, box the date, copy it. Calls done(profile or null). */
export function calibrator(tape, at, done) {
  const duration = tape.info.duration;
  const image = h("img", { alt: "" });
  // the frame is analysed at a fixed size: give it back the shape of the picture
  const aspect = tape.info.aspect || tape.info.width / tape.info.height;
  image.style.aspectRatio = aspect;
  const mark = h("div", { className: "selection", hidden: true });
  const zoom = h("div", { className: "zoom", hidden: true });
  const position = h("span", { className: "muted" });
  const date = h("input", { type: "date", required: true });
  const name = h("input", { type: "text", placeholder: t("profileName") });
  const validate = h("button", { className: "primary wide", disabled: true }, t("validateDetect"));
  const cancel = h("button", { type: "button", className: "quiet wide", onclick: () => done(null) }, t("cancel"));
  const steps = [1, 2, 3].map((n) => h("li", {}, t(`calibrate${n}`)));
  let box = null;
  let anchor = null;

  function step() {
    const current = !box ? 1 : !date.value ? 2 : 3;
    steps.forEach((node, i) => node.classList.toggle("current", i === current - 1));
    validate.disabled = !box || !date.value;
  }

  function show(time) {
    at = Math.min(Math.max(0, time), Math.max(0, duration - 1));
    image.src = `/api/files/${tape.id}/frame?median=1&t=${at.toFixed(2)}`;
    position.textContent = clock(at);
    box = null;
    mark.hidden = zoom.hidden = true;
    step();
  }

  /** The boxed part, enlarged, so that the date can be copied without squinting. */
  function enlarge() {
    const [x, y, w, height] = box;
    if (w < 0.01 || height < 0.01) return;
    zoom.hidden = false;
    zoom.style.aspectRatio = `${w * aspect} / ${height}`;
    zoom.style.backgroundImage = `url("${image.getAttribute("src")}")`;
    zoom.style.backgroundSize = `${100 / w}% ${100 / height}%`;
    zoom.style.backgroundPosition = `${x / (1 - w) * 100}% ${y / (1 - height) * 100}%`;
  }

  const point = (event) => {
    const r = image.getBoundingClientRect();
    const clamp = (v) => Math.min(1, Math.max(0, v));
    return [clamp((event.clientX - r.left) / r.width), clamp((event.clientY - r.top) / r.height)];
  };
  image.addEventListener("pointerdown", (event) => {
    event.preventDefault();
    anchor = point(event);
    image.setPointerCapture(event.pointerId);
  });
  image.addEventListener("pointermove", (event) => {
    if (!anchor) return;
    const [x, y] = point(event);
    box = [Math.min(x, anchor[0]), Math.min(y, anchor[1]), Math.abs(x - anchor[0]), Math.abs(y - anchor[1])];
    Object.assign(mark.style, {
      left: `${box[0] * 100}%`, top: `${box[1] * 100}%`, width: `${box[2] * 100}%`, height: `${box[3] * 100}%`,
    });
    mark.hidden = false;
  });
  image.addEventListener("pointerup", () => {
    anchor = null;
    if (box) enlarge();
    step();
  });
  date.addEventListener("input", step);

  async function submit(event) {
    event.preventDefault();
    if (!box) return;
    // too late to cancel: the camcorder is saved as soon as the server has read the date
    validate.disabled = cancel.disabled = true;
    notify(t("reading"));
    try {
      const profile = await api("POST", "calibrate", { id: tape.id, t: at, box, date: date.value, name: name.value });
      notify(t("calibrated", profile.score[0], profile.score[2]));
      done(profile);
    } catch (error) {
      notify(error.message);
      cancel.disabled = false;
      step();
    }
  }

  // as large as fits the column and the window, without distorting the picture
  const frame = h("div", { className: "stage" }, image, mark);
  frame.style.maxWidth = `${68 * aspect}vh`;
  show(at);

  return h("div", { className: "calibration" },
    h("div", {}, frame,
      h("div", { className: "row" },
        h("button", { type: "button", onclick: () => show(at - STEP) }, t("previousPicture")),
        h("button", { type: "button", onclick: () => show(at + STEP) }, t("nextPicture")),
        position)),
    h("form", { onsubmit: submit },
      h("h1", {}, t("calibrateHeading")),
      h("p", { className: "muted" }, t("calibrateHelp")),
      h("ol", {}, steps),
      zoom,
      h("label", { className: "field-label" }, t("dateShown"), date),
      h("label", { className: "field-label" }, t("profileName"), name),
      validate,
      cancel));
}
