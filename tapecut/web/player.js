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

  const time = () => offset + video.currentTime;
  const toggle = () => (video.paused ? video.play().catch(() => {}) : video.pause());
  const position = h("span", { className: "clock" });
  const play = h("button", { title: t("play"), "aria-label": t("play"), onclick: toggle }, "▶");

  function report(at) {
    position.textContent = `${clock(at)} / ${clock(duration)}`;
    onTime(at);
  }
  function seek(target) {
    const at = Math.min(Math.max(0, target), duration);
    if (!live) {
      video.currentTime = at;
    } else {
      const playing = !video.paused;
      offset = at;
      video.src = `${base}/stream?t=${at.toFixed(2)}`;
      if (playing) video.play().catch(() => {});
    }
    report(at);
  }

  video.addEventListener("click", toggle);
  video.addEventListener("play", () => { play.textContent = "❚❚"; });
  video.addEventListener("pause", () => { play.textContent = "▶"; });
  video.addEventListener("timeupdate", () => report(time()));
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
  const node = h("div", { className: "player" }, h("div", { className: "stage" }, video), controls);
  report(0);

  return {
    node, video, live, time, seek, toggle,
    close() {
      video.pause();
      video.removeAttribute("src");
      video.load();
    },
  };
}
