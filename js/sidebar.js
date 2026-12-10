import { icon } from "./icons.js";
import { applyI18n, t } from "./i18n.js";
import { GROUPS } from "./tools.js";

export function mountSidebar(root, state) {
  const groups = GROUPS.map((group) => {
    const items = group.items
      .map((item) => {
        const pending = item.mode === "pending";
        const shortcut = item.shortcut ? `<span class="kbd">${item.shortcut}</span>` : "";
        const badge = pending ? `<span class="badge" data-i18n="badge.pending"></span>` : "";
        return `<button type="button" class="nav-item" data-tool="${item.id}" data-tip="${item.label}" data-tip-label data-shortcut="${item.shortcut ?? ""}" data-pending="${pending}">
          <span class="nav-ico">${icon(item.icon)}</span>
          <span class="nav-label" dir="auto" data-i18n="${item.label}"></span>
          ${shortcut}
          ${badge}
        </button>`;
      })
      .join("");
    return `<section class="nav-group" aria-labelledby="group-${group.id}">
      <h2 class="group-label" id="group-${group.id}" data-group-tip="${group.label}">
        <span class="nav-ico">${icon(group.icon)}</span>
        <span dir="auto" data-i18n="${group.label}"></span>
      </h2>
      ${items}
    </section>`;
  }).join("");

  root.innerHTML = `
    <div class="sidebar-head">
      <button type="button" class="hamburger" data-action="sidebar" data-tip="sidebar.collapse" data-tip-label aria-expanded="true" aria-controls="sidebar-nav">
        ${icon("hamburger")}
      </button>
      <span class="sidebar-title" dir="auto" data-i18n="sidebar.tools"></span>
    </div>
    <div class="sidebar-nav" id="sidebar-nav">
      ${groups}
      <section class="nav-group" aria-labelledby="group-settings">
        <h2 class="group-label" id="group-settings" data-group-tip="group.settings">
          <span class="nav-ico">${icon("gear")}</span>
          <span dir="auto" data-i18n="group.settings"></span>
        </h2>
        <div class="setting" data-action="language" data-tip="setting.language" data-tip-label>
          <span class="nav-ico">${icon("language")}</span>
          <span class="nav-label" dir="auto" data-i18n="setting.language"></span>
          <div class="seg" role="group">
            <button type="button" data-lang="en" aria-pressed="true">EN</button>
            <button type="button" data-lang="fa" aria-pressed="false">فا</button>
          </div>
        </div>
        <button type="button" class="setting" data-action="snap" data-tip="setting.snap" data-tip-label aria-pressed="false">
          <span class="nav-ico">${icon("snap")}</span>
          <span class="nav-label" dir="auto" data-i18n="setting.snap"></span>
          <span class="switch" aria-hidden="true"></span>
        </button>
      </section>
    </div>
  `;

  root.addEventListener("click", (event) => {
    const lang = event.target.closest("[data-lang]");
    if (lang) {
      state.setLang(lang.dataset.lang);
      return;
    }
    const tool = event.target.closest("[data-tool]");
    if (tool) {
      state.setTool(tool.dataset.tool);
      return;
    }
    const action = event.target.closest("[data-action]");
    if (!action) return;
    if (action.dataset.action === "sidebar") state.toggleSidebar();
    if (action.dataset.action === "language" && root.classList.contains("is-collapsed")) state.toggleLang();
    if (action.dataset.action === "snap") state.toggleSnap();
  });

  let seenLang = "";
  let seenCollapsed = null;

  function localize() {
    applyI18n(root, state.data.lang);
    const button = root.querySelector(".hamburger");
    const key = state.data.sidebarCollapsed ? "sidebar.expand" : "sidebar.collapse";
    button.dataset.tip = key;
    const label = t(state.data.lang, key);
    button.dataset.tooltip = label;
    button.setAttribute("aria-label", label);
    if (root.classList.contains("is-collapsed")) button.removeAttribute("title");
    else button.title = label;
    root.querySelectorAll("[data-group-tip]").forEach((el) => {
      el.dataset.tooltip = t(state.data.lang, el.dataset.groupTip);
    });
  }

  function sync() {
    root.classList.toggle("is-collapsed", state.data.sidebarCollapsed);
    const button = root.querySelector(".hamburger");
    button.setAttribute("aria-expanded", String(!state.data.sidebarCollapsed));
    root.querySelectorAll("[data-tool]").forEach((el) => {
      const active = el.dataset.tool === state.data.tool;
      el.classList.toggle("active", active);
      el.setAttribute("aria-pressed", String(active));
    });
    root.querySelectorAll("[data-lang]").forEach((el) => {
      el.setAttribute("aria-pressed", String(el.dataset.lang === state.data.lang));
    });
    root.querySelector('[data-action="snap"]').setAttribute("aria-pressed", String(state.data.snap));
    if (seenLang !== state.data.lang || seenCollapsed !== state.data.sidebarCollapsed) {
      seenLang = state.data.lang;
      seenCollapsed = state.data.sidebarCollapsed;
      localize();
    }
  }

  return { localize, sync };
}
