import { api } from "./api.js";
import { clock, h } from "./dom.js";
import { t } from "./i18n.js";

export async function filesView(view) {
  const list = h("div", { className: "scroll" });
  const button = h("button", { className: "primary", onclick: scan }, t("scan"));
  view.append(h("div", { className: "row" }, button), list);

  async function scan() {
    button.disabled = true;
    try {
      const { files } = await api("POST", "scan");
      list.replaceChildren(files.length ? table(files) : h("p", {}, t("noFiles")));
    } finally {
      button.disabled = false;
    }
  }
  await scan();
}

function table(files) {
  return h("table", {},
    h("tr", {}, ["name", "duration", "segments", "exported"].map((k) => h("th", {}, t(k)))),
    files.map((file) => h("tr", {},
      h("td", {}, file.error ? file.name : h("a", { href: `#tape/${file.id}` }, file.name),
        file.error && h("div", { className: "flag" }, file.error)),
      h("td", {}, file.info ? clock(file.info.duration) : ""),
      h("td", {}, file.segments ?? "", file.analysed && h("span", { className: "muted" }, ` (${t("analysed")})`)),
      h("td", {}, file.exported ?? ""))));
}
