import { createState } from "./state.js";
import { applyI18n } from "./i18n.js";
import { mountWorkspace } from "./workspace.js";
import { mountToolbar } from "./toolbar.js";
import { mountSidebar } from "./sidebar.js";
import { mountStatusbar } from "./statusbar.js";
import { mountHelp } from "./help.js";
import { bindShortcuts } from "./shortcuts.js";

const state = createState();
const stage = document.querySelector("#stage");
const canvas = document.querySelector("#grid");
const workspace = mountWorkspace(stage, canvas, state);
const toolbar = mountToolbar(document.querySelector("#toolbar"), state, workspace);
const sidebar = mountSidebar(document.querySelector("#sidebar"), state);
const statusbar = mountStatusbar(document.querySelector("#status"), state);
const help = mountHelp(document.querySelector("#shortcuts"), state);
const scrim = document.querySelector("#scrim");

bindShortcuts(state, workspace);

function narrow() {
  return window.innerWidth <= 800;
}

function render(type) {
  const langChanged = document.documentElement.lang !== state.data.lang;
  if (langChanged || type === "init") {
    applyI18n(document, state.data.lang);
    toolbar.localize();
    sidebar.localize();
  }
  toolbar.sync();
  sidebar.sync();
  statusbar.sync();
  help.sync();
  const overlay = narrow() && !state.data.sidebarCollapsed;
  scrim.hidden = !overlay;
  document.querySelector("#app").classList.toggle("sidebar-collapsed", state.data.sidebarCollapsed);
}

scrim.addEventListener("click", () => state.collapseSidebar());

document.addEventListener("pointerdown", (event) => {
  if (!state.data.helpOpen) return;
  if (event.target.closest("#shortcuts, [data-action='help']")) return;
  state.closeHelp();
});

state.subscribe((type) => {
  if (type === "pointer") {
    statusbar.sync();
    return;
  }
  render(type);
});

render("init");
