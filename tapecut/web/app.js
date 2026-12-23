import { api } from "./api.js";
import { notify } from "./dom.js";
import { editorView } from "./editor.js";
import { filesView } from "./files.js";
import { setLanguage, t } from "./i18n.js";
import { showLibrary } from "./library.js";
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
    // each page draws into its own boxes: a slow, outdated one stays detached
    const box = document.createElement("div");
    const header = { crumb: document.createElement("span"), actions: document.createElement("div") };
    header.actions.className = "actions";
    view.replaceChildren(box);
    document.getElementById("crumb").replaceChildren(header.crumb);
    document.getElementById("actions").replaceChildren(header.actions);
    // the editor is a viewing room: dark whatever the system says
    document.documentElement.classList.toggle("room", page === "tape");
    showLibrary(page === "tape" ? id : "", state.settings).catch((error) => notify(error.message));
    let close;
    if (page === "settings") await settingsView(box, state);
    else if (page === "tape") close = await editorView(box, state, id, header);
    else close = await filesView(box, state, header);
    if (mine === latest) leave = close ?? null;
    else close?.();
  } catch (error) {
    notify(error.message);
  }
}

addEventListener("hashchange", route);
addEventListener("tapecut:reload", route);
addEventListener("unhandledrejection", (event) => notify(event.reason.message));
route();
