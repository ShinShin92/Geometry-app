import { icon, logo } from "./icons.js";
import { applyI18n } from "./i18n.js";

export function mountToolbar(root, state, workspace) {
  root.innerHTML = `
    <div class="brand">
      ${logo()}
      <span class="brand-name" data-i18n="app.name"></span>
    </div>
    <span class="sep" aria-hidden="true"></span>
    <div class="tool-group" role="group" aria-label="History">
      <button type="button" class="tool-btn" data-action="undo" data-tip="cmd.undo" data-tip-label data-shortcut="Ctrl+Z">${icon("undo")}</button>
      <button type="button" class="tool-btn" data-action="redo" data-tip="cmd.redo" data-tip-label data-shortcut="Ctrl+Y">${icon("redo")}</button>
    </div>
    <span class="sep" aria-hidden="true"></span>
    <div class="tool-group" role="group" aria-label="Zoom">
      <button type="button" class="tool-btn" data-action="zoom-out" data-tip="cmd.zoomOut" data-tip-label data-shortcut="Ctrl+−">${icon("zoomOut")}</button>
      <button type="button" class="zoom-readout" data-action="reset" data-tip="cmd.reset" data-tip-label data-shortcut="Ctrl+0">100%</button>
      <button type="button" class="tool-btn" data-action="zoom-in" data-tip="cmd.zoomIn" data-tip-label data-shortcut="Ctrl++">${icon("zoomIn")}</button>
      <button type="button" class="tool-btn" data-action="reset" data-tip="cmd.reset" data-tip-label data-shortcut="Ctrl+0">${icon("reset")}</button>
    </div>
    <span class="sep" aria-hidden="true"></span>
    <div class="tool-group" role="group" aria-label="View">
      <button type="button" class="tool-btn" data-action="grid" data-tip="cmd.grid" data-tip-label aria-pressed="true">${icon("grid")}</button>
      <button type="button" class="tool-btn" data-action="axes" data-tip="cmd.axes" data-tip-label aria-pressed="true">${icon("axes")}</button>
    </div>
    <span class="toolbar-spacer"></span>
    <button type="button" class="tool-btn" data-action="help" data-tip="cmd.help" data-tip-label data-shortcut="?">${icon("help")}</button>
  `;

  root.addEventListener("click", (event) => {
    const button = event.target.closest("[data-action]");
    if (!button || button.disabled) return;
    const { w, h } = workspace.size();
    switch (button.dataset.action) {
      case "undo":
        state.undo();
        break;
      case "redo":
        state.redo();
        break;
      case "zoom-in":
        state.zoomCenter(w, h, 1.2);
        break;
      case "zoom-out":
        state.zoomCenter(w, h, 1 / 1.2);
        break;
      case "reset":
        state.resetView(w, h);
        break;
      case "grid":
        state.toggleGrid();
        break;
      case "axes":
        state.toggleAxes();
        break;
      case "help":
        state.toggleHelp();
        break;
      default:
        break;
    }
  });

  function localize() {
    applyI18n(root, state.data.lang);
  }

  function sync() {
    const { showGrid, showAxes, helpOpen, view } = state.data;
    root.querySelector('[data-action="undo"]').disabled = !state.canUndo();
    root.querySelector('[data-action="redo"]').disabled = !state.canRedo();
    root.querySelector('[data-action="grid"]').setAttribute("aria-pressed", String(showGrid));
    root.querySelector('[data-action="axes"]').setAttribute("aria-pressed", String(showAxes));
    root.querySelector('[data-action="help"]').setAttribute("aria-pressed", String(helpOpen));
    const percent = Math.round((view.scale / workspace.baseScale) * 100);
    root.querySelector(".zoom-readout").textContent = `${percent}%`;
  }

  return { localize, sync };
}
