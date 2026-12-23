import { api } from "./api.js";
import { h } from "./dom.js";
import { t } from "./i18n.js";

const CODECS = { compatible: "H.264", compact: "HEVC", maximum: "AV1" };

/** Shows the clips about to be written and asks once. Resolves true to export. */
export async function confirmExport(tapeId) {
  const { output, profile, clips } = await api("GET", `files/${tapeId}/plan`);
  const missing = clips.filter((c) => !c.done).length;
  return new Promise((resolve) => {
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
}
