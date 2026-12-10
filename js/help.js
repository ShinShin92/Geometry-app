import { icon } from "./icons.js";
import { t } from "./i18n.js";

const ROWS = [
  ["V", "tool.select"],
  ["H", "tool.pan"],
  ["K", "tool.coordinates"],
  ["P", "tool.point"],
  ["L", "tool.line"],
  ["S", "tool.segment"],
  ["R", "tool.ray"],
  ["C", "tool.circle"],
  ["N", "tool.polygon"],
  ["G", "cmd.grid"],
  ["A", "cmd.axes"],
  ["B", "sidebar.toggle"],
  ["Ctrl + +", "cmd.zoomIn"],
  ["Ctrl + −", "cmd.zoomOut"],
  ["Ctrl + 0", "cmd.reset"],
  ["Ctrl + Z", "cmd.undo"],
  ["Ctrl + Y", "cmd.redo"],
  ["↑ ↓ ← →", "cmd.panKeys"],
  ["Space", "cmd.spacePan"],
  ["?", "cmd.help"],
];

export function mountHelp(root, state) {
  root.innerHTML = `
    <div class="help-head">
      <h2 data-i18n="help.title"></h2>
      <button type="button" class="tool-btn" data-action="close-help" data-tip="help.close" data-tip-label>${icon("close")}</button>
    </div>
    <ul class="help-list"></ul>
  `;
  const list = root.querySelector(".help-list");
  list.innerHTML = ROWS.map(
    ([keys, label]) => `<li><span class="kbd">${keys}</span><span dir="auto" data-help="${label}"></span></li>`,
  ).join("");

  root.addEventListener("click", (event) => {
    if (event.target.closest("[data-action='close-help']")) state.closeHelp();
  });

  function sync() {
    const { lang, helpOpen } = state.data;
    root.hidden = !helpOpen;
    root.querySelector("[data-i18n='help.title']").textContent = t(lang, "help.title");
    const close = root.querySelector("[data-action='close-help']");
    close.title = t(lang, "help.close");
    close.setAttribute("aria-label", t(lang, "help.close"));
    root.querySelectorAll("[data-help]").forEach((el) => {
      el.textContent = t(lang, el.dataset.help);
    });
  }

  return { sync };
}
