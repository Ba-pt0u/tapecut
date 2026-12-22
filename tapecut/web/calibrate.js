import { api } from "./api.js";
import { h, notify } from "./dom.js";
import { t } from "./i18n.js";

/** Replaces the player with a still frame on which the user boxes the date. */
export function calibrator(tape, at, done) {
  const image = h("img", { src: `/api/files/${tape.id}/frame?median=1&t=${at.toFixed(2)}`, alt: "" });
  // the frame is analysed at a fixed size: give it back the shape of the picture
  const aspect = tape.info.aspect || tape.info.width / tape.info.height;
  image.style.aspectRatio = aspect;
  const mark = h("div", { className: "selection", hidden: true });
  const date = h("input", { type: "date", required: true });
  const name = h("input", { type: "text", placeholder: t("profileName") });
  let box = null;
  let anchor = null;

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
  image.addEventListener("pointerup", () => { anchor = null; });

  async function submit(event) {
    event.preventDefault();
    if (!box) return;
    const button = event.submitter;
    button.disabled = true;
    notify(t("reading"));
    try {
      const profile = await api("POST", "calibrate", { id: tape.id, t: at, box, date: date.value, name: name.value });
      notify(t("calibrated", profile.score[0], profile.score[2]));
      done(profile);
    } catch (error) {
      notify(error.message);
      button.disabled = false;
    }
  }

  // as large as fits the column and the window, without distorting the picture
  const frame = h("div", { className: "stage" }, image, mark);
  frame.style.maxWidth = `${48 * aspect}vh`;

  return h("div", {},
    h("p", {}, t("calibrateHelp")),
    frame,
    h("form", { className: "row", onsubmit: submit },
      h("label", {}, `${t("dateShown")} `, date), name,
      h("button", { className: "primary" }, t("validate")),
      h("button", { type: "button", onclick: () => done(null) }, t("cancel"))));
}
