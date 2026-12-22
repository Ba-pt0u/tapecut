import { api } from "./api.js";
import { notify } from "./dom.js";
import { editorView } from "./editor.js";
import { filesView } from "./files.js";
import { setLanguage, t } from "./i18n.js";
import { settingsView } from "./settings.js";

const view = document.getElementById("view");
let leave = null;
let latest = 0;

async function route() {
  const mine = ++latest;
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
    if (mine !== latest) return;
    // each page draws into its own box: a slow, outdated one stays detached
    const box = document.createElement("div");
    view.replaceChildren(box);
    view.classList.toggle("wide", page === "tape");
    if (page === "settings") await settingsView(box, state);
    else if (page === "tape") {
      const close = await editorView(box, state, id);
      if (mine === latest) leave = close;
      else close();
    } else {
      const close = await filesView(box, state);
      if (mine === latest) leave = close;
      else close();
    }
  } catch (error) {
    notify(error.message);
  }
}

addEventListener("hashchange", route);
addEventListener("unhandledrejection", (event) => notify(event.reason.message));
route();
