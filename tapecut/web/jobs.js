import { api } from "./api.js";
import { h } from "./dom.js";
import { t } from "./i18n.js";

export const ACTIVE = ["queued", "running"];

const state = (job) => {
  const parts = [`${t(`${job.kind}_job`)} : ${t(job.status)}`];
  if (job.status === "running" && job.remaining > 0) {
    parts.push(job.remaining < 90 ? t("lessThanMinute") : t("minutesLeft", Math.round(job.remaining / 60)));
  }
  return parts.join(" · ");
};

/** One line per job: state, time remaining, progress, cancel. */
export function jobRow(job) {
  const active = ACTIVE.includes(job.status);
  return h("div", { className: "row job", "data-job": job.id },
    h("span", {}, state(job)),
    active && h("progress", { value: job.progress }),
    active && h("button", { onclick: () => api("DELETE", `jobs/${job.id}`) }, t("cancel")),
    job.error && h("span", { className: "flag" }, job.error));
}

/** Refresh rows in place, so that nothing else on the page moves. */
export function updateJobRows(root, jobs) {
  for (const job of jobs) {
    const row = root.querySelector(`[data-job="${job.id}"]`);
    if (!row) continue;
    row.querySelector("span").textContent = state(job);
    const bar = row.querySelector("progress");
    if (bar) bar.value = job.progress;
  }
}
