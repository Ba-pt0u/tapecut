import { h } from "./dom.js";

/**
 * Plays the original when the browser can, else a proxy, else a live conversion.
 * A live stream cannot be sought: seeking restarts it at the wanted time.
 */
export function createPlayer(tape, onTime) {
  const base = `/api/files/${tape.id}`;
  const live = !tape.direct && !tape.proxy;
  const source = tape.direct ? `${base}/video` : `${base}/video?proxy=1`;
  const video = h("video", { controls: true, preload: "metadata" });
  let offset = 0;

  const time = () => offset + video.currentTime;
  function seek(target) {
    const at = Math.min(Math.max(0, target), tape.info.duration);
    if (!live) {
      video.currentTime = at;
    } else {
      const playing = !video.paused;
      offset = at;
      video.src = `${base}/stream?t=${at.toFixed(2)}`;
      if (playing) video.play();
    }
    onTime(at);
  }
  video.addEventListener("timeupdate", () => onTime(time()));
  video.src = live ? `${base}/stream?t=0` : source;

  return {
    video, live, time, seek,
    close() {
      video.pause();
      video.removeAttribute("src");
      video.load();
    },
  };
}
