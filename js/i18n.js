const STRINGS = {
  en: {
    "app.name": "Geometry",
    "sidebar.tools": "Tools",
    "sidebar.expand": "Expand sidebar",
    "sidebar.collapse": "Collapse sidebar",
    "sidebar.toggle": "Toggle sidebar",
    "group.geometry": "Geometry",
    "group.drawing": "Drawing Tools",
    "group.transform": "Transformations",
    "group.measure": "Measurements",
    "group.settings": "Settings",
    "tool.select": "Select",
    "tool.point": "Point",
    "tool.line": "Line",
    "tool.segment": "Segment",
    "tool.ray": "Ray",
    "tool.circle": "Circle",
    "tool.polygon": "Polygon",
    "tool.pan": "Pan",
    "tool.midpoint": "Midpoint",
    "tool.intersection": "Intersection",
    "tool.perpendicular": "Perpendicular",
    "tool.parallel": "Parallel",
    "tool.translate": "Translate",
    "tool.rotate": "Rotate",
    "tool.reflect": "Reflect",
    "tool.scale": "Scale",
    "tool.distance": "Distance",
    "tool.angle": "Angle",
    "tool.area": "Area",
    "tool.coordinates": "Coordinates",
    "setting.language": "Language",
    "setting.snap": "Snap to grid",
    "cmd.undo": "Undo",
    "cmd.redo": "Redo",
    "cmd.zoomIn": "Zoom in",
    "cmd.zoomOut": "Zoom out",
    "cmd.reset": "Reset view",
    "cmd.grid": "Toggle grid",
    "cmd.axes": "Toggle axes",
    "cmd.help": "Keyboard shortcuts",
    "cmd.panKeys": "Pan view",
    "cmd.spacePan": "Pan while held",
    "badge.pending": "Pending",
    "status.pending": "Pending — this tool waits for the geometry engine. Scroll to zoom, hold Space to pan.",
    "status.select": "Drag to pan the workspace. Scroll to zoom.",
    "status.pan": "Drag to pan. Scroll to zoom.",
    "status.coordinates": "Live cursor coordinates. Drag to pan, scroll to zoom.",
    "help.title": "Shortcuts",
    "help.close": "Close shortcuts",
    "canvas.label": "Cartesian geometry workspace",
    "coord.x": "x",
    "coord.y": "y",
  },
  fa: {
    "app.name": "هندسه",
    "sidebar.tools": "ابزارها",
    "sidebar.expand": "باز کردن نوار",
    "sidebar.collapse": "بستن نوار",
    "sidebar.toggle": "نوار کناری",
    "group.geometry": "هندسه",
    "group.drawing": "ابزارهای رسم",
    "group.transform": "تبدیل‌ها",
    "group.measure": "اندازه‌گیری",
    "group.settings": "تنظیمات",
    "tool.select": "انتخاب",
    "tool.point": "نقطه",
    "tool.line": "خط",
    "tool.segment": "پاره‌خط",
    "tool.ray": "نیم‌خط",
    "tool.circle": "دایره",
    "tool.polygon": "چندضلعی",
    "tool.pan": "جابه‌جایی",
    "tool.midpoint": "نقطه وسط",
    "tool.intersection": "تقاطع",
    "tool.perpendicular": "عمود",
    "tool.parallel": "موازی",
    "tool.translate": "انتقال",
    "tool.rotate": "دوران",
    "tool.reflect": "بازتاب",
    "tool.scale": "مقیاس",
    "tool.distance": "فاصله",
    "tool.angle": "زاویه",
    "tool.area": "مساحت",
    "tool.coordinates": "مختصات",
    "setting.language": "زبان",
    "setting.snap": "چسبیدن به شبکه",
    "cmd.undo": "واگرد",
    "cmd.redo": "ازنو",
    "cmd.zoomIn": "بزرگ‌نمایی",
    "cmd.zoomOut": "کوچک‌نمایی",
    "cmd.reset": "بازنشانی نما",
    "cmd.grid": "نمایش شبکه",
    "cmd.axes": "نمایش محورها",
    "cmd.help": "میانبرهای صفحه‌کلید",
    "cmd.panKeys": "جابه‌جایی نما",
    "cmd.spacePan": "جابه‌جایی با نگه داشتن",
    "badge.pending": "در انتظار",
    "status.pending": "در انتظار موتور هندسه. برای بزرگ‌نمایی اسکرول کنید و برای جابه‌جایی Space را نگه دارید.",
    "status.select": "برای جابه‌جایی بکشید. برای بزرگ‌نمایی اسکرول کنید.",
    "status.pan": "بکشید تا نما جابه‌جا شود. برای بزرگ‌نمایی اسکرول کنید.",
    "status.coordinates": "مختصات زنده مکان‌نما. بکشید یا اسکرول کنید.",
    "help.title": "میانبرها",
    "help.close": "بستن میانبرها",
    "canvas.label": "صفحه مختصات هندسه",
    "coord.x": "x",
    "coord.y": "y",
  },
};

export function t(lang, key) {
  return STRINGS[lang]?.[key] ?? STRINGS.en[key] ?? key;
}

export function applyI18n(root, lang) {
  root.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = t(lang, el.dataset.i18n);
  });
  root.querySelectorAll("[data-tip]").forEach((el) => {
    let text = t(lang, el.dataset.tip);
    if (el.dataset.shortcut) text += ` (${el.dataset.shortcut})`;
    if (el.dataset.pending === "true") text += ` — ${t(lang, "badge.pending")}`;
    el.dataset.tooltip = text;
    if (el.hasAttribute("data-tip-label")) {
      el.setAttribute("aria-label", text);
    }
    const collapsed = Boolean(el.closest(".sidebar.is-collapsed"));
    if (collapsed) el.removeAttribute("title");
    else el.title = text;
  });
  document.documentElement.lang = lang === "fa" ? "fa" : "en";
  const canvas = document.querySelector("#grid");
  if (canvas) canvas.setAttribute("aria-label", t(lang, "canvas.label"));
}
