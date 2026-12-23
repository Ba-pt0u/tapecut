import { clock, h } from "./dom.js";
import { t } from "./i18n.js";

/**
 * Plays the original when the browser can, else a proxy, else a live conversion.
 * A live stream cannot be sought: seeking restarts it at the wanted time. The browser's own
 * bar would then show wrong times, so the controls are ours and the timeline is the seek bar.
 */
export function createPlayer(tape, onTime) {
  const base = `/api/files/${tape.id}`;
  const live = !tape.direct && !tape.proxy;
  const source = tape.direct ? `${base}/video` : `${base}/video?proxy=1`;
  const duration = tape.info.duration;
  const video = h("video", { preload: "metadata", playsInline: true });
  let offset = 0;

  // the picture shown while the video cannot: dragging the timeline, or a conversion restarting
  const still = h("img", { className: "still", alt: "", hidden: true });
  let wanted = null;
  let loading = false;
  let scrubbing = false;
  let resume = false; // was playing when the dragging started

  function load() {
    if (loading || wanted === null) return;
    loading = true;
    still.src = `${base}/thumb?w=640&t=${wanted.toFixed(1)}`;
    wanted = null;
  }
  // one picture at a time: the newest position wins
  still.addEventListener("load", () => {
    loading = false;
    if (scrubbing || video.readyState < 2) still.hidden = false;
    load();
  });
  still.addEventListener("error", () => { loading = false; load(); });

  function show(at) {
    wanted = at;
    load();
  }
  const uncover = () => { if (!scrubbing) still.hidden = true; };

  const time = () => offset + video.currentTime;
  const toggle = () => (video.paused ? video.play().catch(() => {}) : video.pause());
  const position = h("span", { className: "clock" });
  const play = h("button", { title: t("play"), "aria-label": t("play"), onclick: toggle }, "▶");

  function report(at) {
    position.textContent = `${clock(at)} / ${clock(duration)}`;
    onTime(at);
  }
  const clamp = (target) => Math.min(Math.max(0, target), duration);
  /** Look at a moment without moving the video: cheap, for dragging. */
  function preview(target) {
    if (!scrubbing) resume = !video.paused;
    scrubbing = true;
    video.pause();
    const at = clamp(target);
    show(at);
    report(at);
  }
  function seek(target) {
    const at = clamp(target);
    const playing = scrubbing ? resume : !video.paused;
    scrubbing = false;
    if (!live) {
      video.currentTime = at;
      if (playing) video.play().catch(() => {});
    } else {
      offset = at;
      show(at);
      video.src = `${base}/stream?t=${at.toFixed(2)}`;
      if (playing) video.play().catch(() => {});
    }
    report(at);
  }

  video.addEventListener("seeked", uncover);
  video.addEventListener("loadeddata", uncover);
  video.addEventListener("playing", uncover);
  still.addEventListener("click", () => { scrubbing = false; toggle(); });
  video.addEventListener("click", toggle);
  video.addEventListener("play", () => { play.textContent = "❚❚"; });
  video.addEventListener("pause", () => { play.textContent = "▶"; });
  video.addEventListener("timeupdate", () => { if (!scrubbing) report(time()); });
  video.src = live ? `${base}/stream?t=0` : source;

  const button = (label, text, onclick) => h("button", { title: t(label), "aria-label": t(label), onclick }, text);
  const controls = h("div", { className: "controls" },
    button("back", "−5 s", () => seek(time() - 5)), play, button("forward", "+5 s", () => seek(time() + 5)),
    position,
    button("mute", "🔊", (e) => {
      video.muted = !video.muted;
      e.target.textContent = video.muted ? "🔇" : "🔊";
    }),
    button("fullscreen", "⛶", () => {
      // the container, so that the controls stay reachable
      if (document.fullscreenElement) document.exitFullscreen();
      else node.requestFullscreen?.();
    }));
  // the stage keeps the shape of the picture: nothing moves while the video loads
  const aspect = tape.info.aspect || tape.info.width / tape.info.height;
  const stage = h("div", { className: "stage" }, video, still);
  stage.style.setProperty("--aspect", aspect);
  // the screen takes what the page leaves; the stage fits inside it
  const node = h("div", { className: "player" }, h("div", { className: "screen" }, stage), controls);
  report(0);

  return {
    node, controls, video, live, time, seek, preview, toggle,
    close() {
      video.pause();
      video.removeAttribute("src");
      video.load();
    },
  };
}
