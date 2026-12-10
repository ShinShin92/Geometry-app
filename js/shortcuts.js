import { toolForKey } from "./tools.js";

function chromeFocused(event) {
  const el = event.target;
  if (!el || el === document.body || el === document.documentElement) return false;
  return Boolean(el.closest("input, textarea, select, [contenteditable='true']"));
}

function buttonFocused() {
  const el = document.activeElement;
  return Boolean(el && el.closest && el.closest("button, a, input, textarea, select"));
}

export function bindShortcuts(state, workspace) {
  let nudgeTimer = 0;

  function nudge(dx, dy) {
    state.beginGesture();
    state.panBy(dx, dy);
    window.clearTimeout(nudgeTimer);
    nudgeTimer = window.setTimeout(() => state.endGesture(), 180);
  }

  window.addEventListener("keydown", (event) => {
    if (chromeFocused(event)) return;
    const key = event.key;
    const lower = key.toLowerCase();

    if (key === "Escape") {
      if (state.data.helpOpen) {
        state.closeHelp();
        return;
      }
      if (window.innerWidth <= 800 && !state.data.sidebarCollapsed) {
        state.collapseSidebar();
        return;
      }
      state.setTool("select");
      return;
    }

    if ((event.ctrlKey || event.metaKey) && !event.altKey) {
      if (lower === "z") {
        event.preventDefault();
        if (event.shiftKey) state.redo();
        else state.undo();
        return;
      }
      if (lower === "y") {
        event.preventDefault();
        state.redo();
        return;
      }
      if (key === "+" || key === "=") {
        event.preventDefault();
        const { w, h } = workspace.size();
        state.zoomCenter(w, h, 1.2);
        return;
      }
      if (key === "-" || key === "_") {
        event.preventDefault();
        const { w, h } = workspace.size();
        state.zoomCenter(w, h, 1 / 1.2);
        return;
      }
      if (key === "0") {
        event.preventDefault();
        const { w, h } = workspace.size();
        state.resetView(w, h);
        return;
      }
      return;
    }

    if (event.altKey || event.ctrlKey || event.metaKey) return;

    if (event.code === "Space") {
      if (buttonFocused()) return;
      event.preventDefault();
      if (!event.repeat) state.setSpacePan(true);
      return;
    }

    if (key === "?" || (event.shiftKey && key === "/")) {
      event.preventDefault();
      state.toggleHelp();
      return;
    }

    const step = event.shiftKey ? 120 : 48;
    if (key === "ArrowLeft" || key === "ArrowRight" || key === "ArrowUp" || key === "ArrowDown") {
      event.preventDefault();
      const dx = key === "ArrowLeft" ? step : key === "ArrowRight" ? -step : 0;
      const dy = key === "ArrowUp" ? step : key === "ArrowDown" ? -step : 0;
      nudge(dx, dy);
      return;
    }

    if (key === "Home") {
      const { w, h } = workspace.size();
      state.resetView(w, h);
      return;
    }

    if (event.repeat || event.shiftKey) return;

    if (lower === "g") {
      state.toggleGrid();
      return;
    }
    if (lower === "a") {
      state.toggleAxes();
      return;
    }
    if (lower === "b") {
      state.toggleSidebar();
      return;
    }
    const tool = toolForKey(lower);
    if (tool) state.setTool(tool.id);
  });

  window.addEventListener("keyup", (event) => {
    if (event.code === "Space") state.setSpacePan(false);
  });
  window.addEventListener("blur", () => state.setSpacePan(false));
}
