import { api } from "./api.js";
import { notify } from "./dom.js";
import { editorView } from "./editor.js";
import { filesView } from "./files.js";
import { setLanguage, t } from "./i18n.js";
import { settingsView } from "./settings.js";

const view = document.getElementById("view");
let leave = null;

async function route() {
  leave?.();
  leave = null;
  notify("");
  try {
    const state = await api("GET", "state");
    setLanguage(state.settings.language);
    const quit = document.getElementById("quit");
    quit.hidden = !state.desktop;
    quit.onclick = async () => {
      await api("POST", "quit");
      document.body.replaceChildren(t("closed"));
    };
    if (!state.ocr) notify(t("noOcr"));
    const [page, id] = location.hash.slice(1).split("/");
    view.replaceChildren();
    if (page === "settings") await settingsView(view, state);
    else if (page === "tape") leave = await editorView(view, state, id);
    else await filesView(view, state);
  } catch (error) {
    notify(error.message);
  }
}

addEventListener("hashchange", route);
addEventListener("unhandledrejection", (event) => notify(event.reason.message));
route();
