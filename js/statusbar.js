import { formatCoord } from "./view-math.js";
import { t } from "./i18n.js";
import { getTool } from "./tools.js";

export function mountStatusbar(root, state) {
  root.innerHTML = `
    <span class="status-dot" hidden></span>
    <p class="status-msg" dir="auto"></p>
    <div class="coords" aria-live="polite">
      <span><span data-i18n="coord.x">x</span> <b id="coord-x">—</b></span>
      <span><span data-i18n="coord.y">y</span> <b id="coord-y">—</b></span>
    </div>
  `;

  function sync() {
    const { lang, tool, pointer, snap } = state.data;
    const item = getTool(tool);
    const pending = item?.mode === "pending";
    const message = pending ? t(lang, "status.pending") : t(lang, item?.hint ?? "status.select");
    const name = t(lang, item?.label ?? "tool.select");
    root.querySelector(".status-msg").textContent = `${name} — ${message}`;
    root.querySelector(".status-dot").hidden = !pending;
    root.classList.toggle("is-pending", pending);
    const sample = pointer ? (snap ? pointer.snapped : pointer.world) : null;
    root.querySelector("#coord-x").textContent = sample ? formatCoord(sample.x) : "—";
    root.querySelector("#coord-y").textContent = sample ? formatCoord(sample.y) : "—";
    root.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(lang, el.dataset.i18n);
    });
    const live = document.querySelector("#live");
    if (live) live.textContent = `${name}. ${message}`;
  }

  return { sync };
}
