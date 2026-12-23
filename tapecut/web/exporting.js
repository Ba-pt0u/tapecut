import { api } from "./api.js";
import { h } from "./dom.js";
import { t } from "./i18n.js";

const CODECS = { compatible: "H.264", compact: "HEVC", maximum: "AV1" };

/**
 * Shows the files about to be written and asks once. Resolves to what was accepted:
 * one {id, plan} per tape with something to write, or nothing.
 */
export async function confirmExport(tapeIds) {
  const plans = await Promise.all(tapeIds.map(async (id) => ({ id, ...await api("GET", `files/${id}/plan`) })));
  const clips = plans.flatMap((p) => p.clips);
  const missing = clips.filter((c) => !c.done).length;
  const { output, profile } = plans[0];
  const accepted = await new Promise((resolve) => {
    const dialog = h("dialog", { className: "export", onclose: () => {
      dialog.remove();
      resolve(dialog.returnValue === "export");
    } },
    h("h2", {}, t("exportTitle", missing)),
    h("p", { className: "muted" }, t("exportWhere", output, CODECS[profile] ?? profile)),
    h("ul", {}, clips.map((clip) => h("li", {}, h("span", {}, clip.name),
      h("span", { className: "muted" }, clip.done ? `✓ ${t("exportedOne")}`
        : t("minutes", Math.max(1, Math.round(clip.seconds / 60))))))),
    h("div", { className: "row end" },
      h("a", { className: "btn quiet", href: "#settings", onclick: () => dialog.close("") }, t("changeSettings")),
      h("button", { onclick: () => dialog.close("") }, t("close")),
      h("button", { className: "primary", disabled: !missing, onclick: () => dialog.close("export") }, t("export"))));
    document.body.append(dialog);
    dialog.showModal();
  });
  return accepted ? plans.filter((p) => p.clips.some((c) => !c.done)).map((p) => ({ id: p.id, plan: p.version })) : [];
}
