import { api } from "./api.js";
import { h, notify } from "./dom.js";
import { setLanguage, t } from "./i18n.js";

export function pickFolder(start) {
  return new Promise((resolve) => {
    const dialog = h("dialog", { onclose: () => { dialog.remove(); resolve(dialog.returnValue); } });
    async function show(path) {
      let data;
      try {
        data = await api("GET", `browse?path=${encodeURIComponent(path)}`);
      } catch (error) {
        if (path) return show("");
        throw error;
      }
      const go = (label, target) => h("li", {}, h("button", { onclick: () => show(target) }, label));
      dialog.replaceChildren(
        h("p", {}, data.path),
        h("ul", {}, data.parent && go(`↑ ${t("up")}`, data.parent),
          data.roots.map((r) => go(r, r)), data.folders.map((f) => go(f.name, f.path))),
        h("div", { className: "row" },
          h("button", { className: "primary", onclick: () => dialog.close(data.path) }, t("here")),
          h("button", { onclick: () => dialog.close("") }, t("cancel"))));
    }
    document.body.append(dialog);
    dialog.showModal();
    show(start);
  });
}

export async function settingsView(view, state) {
  view.className = "panel settings";
  const settings = state.settings;
  const sources = h("div");
  const output = h("span");

  async function store(changes) {
    Object.assign(settings, await api("PUT", "settings", changes));
    if ("language" in changes) {
      setLanguage(settings.language);
      view.replaceChildren();
      await settingsView(view, state);
    }
    drawFolders();
    notify(t("saved"));
  }

  function drawFolders() {
    sources.replaceChildren(...settings.sources.map((path, i) => h("div", { className: "row" }, path,
      h("button", { onclick: () => store({ sources: settings.sources.toSpliced(i, 1) }) }, t("remove")))),
    h("button", { onclick: async () => {
      const path = await pickFolder("");
      if (path) await store({ sources: [...new Set([...settings.sources, path])] });
    } }, t("add")));
    output.textContent = settings.output || "—";
  }

  const field = (key, control) => h("div", { className: "field" }, h("label", {}, t(key)), control);
  const text = (key, name) => field(key, h("input", { type: "text", value: settings[name],
    onchange: (e) => store({ [name]: e.target.value }) }));
  const choice = (key, name, options) => {
    const select = h("select", { onchange: (e) => store({ [name]: e.target.value }) },
      options.map(([value, label]) => h("option", { value }, label)));
    select.value = settings[name];
    return field(key, select);
  };
  const keys = (...values) => values.map((v) => [v, t(v)]);

  view.append(
    field("sources", sources),
    field("output", h("div", { className: "row" }, output, h("button", { onclick: async () => {
      const path = await pickFolder(settings.output);
      if (path) await store({ output: path });
    } }, t("choose")))),
    text("nameTemplate", "name_template"),
    text("dateFormat", "date_format"),
    choice("profile", "profile", keys("compatible", "compact", "maximum")),
    choice("hardware", "hardware", [...keys("auto", "none"), ["nvenc", "NVENC"], ["qsv", "Quick Sync"],
      ["vaapi", "VAAPI"], ["videotoolbox", "VideoToolbox"], ["amf", "AMF"]]),
    choice("deinterlace", "deinterlace", keys("auto", "always", "never")),
    field("proxyHeight", h("input", { type: "number", min: 144, max: 1080, value: settings.proxy_height,
      onchange: (e) => store({ proxy_height: +e.target.value }) })),
    field("geocoding", h("input", { type: "checkbox", checked: settings.geocoding,
      onchange: (e) => store({ geocoding: e.target.checked }) })),
    choice("language", "language", [["", t("auto")], ["en", "English"], ["fr", "Français"]]));
  if (state.password) view.append(field("password", passwordForm()));
  drawFolders();
}

function passwordForm() {
  const input = (label, autocomplete) => h("input", { type: "password", required: true, autocomplete,
    "aria-label": t(label), placeholder: t(label) });
  const current = input("currentPassword", "current-password");
  const fresh = input("newPassword", "new-password");
  const again = input("againPassword", "new-password");
  return h("form", { className: "row", onsubmit: async (event) => {
    event.preventDefault();
    // counted in characters, as the server does
    if ([...fresh.value].length < 8) return notify(t("passwordShort"));
    if (fresh.value !== again.value) return notify(t("passwordsDiffer"));
    try {
      await api("PUT", "password", { current: current.value, new: fresh.value });
    } catch (error) {
      return notify(error.status === 403 ? t("wrongPassword") : error.message);
    }
    location.reload(); // the browser asks for the new one
  } }, current, fresh, again, h("button", { type: "submit" }, t("change")));
}
