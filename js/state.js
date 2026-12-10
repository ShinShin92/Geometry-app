import { BASE_SCALE, zoomAt } from "./view-math.js";

const STORAGE = {
  lang: "geometry.lang",
  sidebar: "geometry.sidebar",
  snap: "geometry.snap",
  grid: "geometry.grid",
  axes: "geometry.axes",
};

function read(key, fallback) {
  try {
    const value = localStorage.getItem(key);
    return value === null ? fallback : value;
  } catch {
    return fallback;
  }
}

function write(key, value) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* private mode and blocked storage can throw */
  }
}

export function createState() {
  const listeners = new Set();
  let gestureBefore = null;

  const narrow = window.innerWidth < 1100;
  const state = {
    lang: read(STORAGE.lang, "en") === "fa" ? "fa" : "en",
    tool: "select",
    snap: read(STORAGE.snap, "0") === "1",
    showGrid: read(STORAGE.grid, "1") !== "0",
    showAxes: read(STORAGE.axes, "1") !== "0",
    sidebarCollapsed: read(STORAGE.sidebar, narrow ? "collapsed" : "expanded") === "collapsed",
    helpOpen: false,
    spacePan: false,
    pointer: null,
    view: { scale: BASE_SCALE, ox: 0, oy: 0 },
  };

  const history = { past: [], future: [] };

  function snapshot() {
    return {
      scale: state.view.scale,
      ox: state.view.ox,
      oy: state.view.oy,
      showGrid: state.showGrid,
      showAxes: state.showAxes,
    };
  }

  function same(a, b) {
    return (
      Math.abs(a.scale - b.scale) < 1e-6 &&
      Math.abs(a.ox - b.ox) < 0.25 &&
      Math.abs(a.oy - b.oy) < 0.25 &&
      a.showGrid === b.showGrid &&
      a.showAxes === b.showAxes
    );
  }

  function emit(type) {
    listeners.forEach((fn) => fn(type));
  }

  function commit(before) {
    if (!before || same(before, snapshot())) return;
    history.past.push(before);
    if (history.past.length > 80) history.past.shift();
    history.future = [];
  }

  function apply(shot) {
    state.view.scale = shot.scale;
    state.view.ox = shot.ox;
    state.view.oy = shot.oy;
    state.showGrid = shot.showGrid;
    state.showAxes = shot.showAxes;
    write(STORAGE.grid, state.showGrid ? "1" : "0");
    write(STORAGE.axes, state.showAxes ? "1" : "0");
  }

  const api = {
    get data() {
      return state;
    },
    canUndo() {
      if (history.past.length > 0) return true;
      return Boolean(gestureBefore && !same(gestureBefore, snapshot()));
    },
    canRedo() {
      return history.future.length > 0;
    },
    subscribe(fn) {
      listeners.add(fn);
      return () => listeners.delete(fn);
    },

    setTool(id) {
      if (state.tool === id) return;
      state.tool = id;
      emit("ui");
    },
    setLang(lang) {
      const next = lang === "fa" ? "fa" : "en";
      if (state.lang === next) return;
      state.lang = next;
      write(STORAGE.lang, next);
      emit("ui");
    },
    toggleLang() {
      api.setLang(state.lang === "en" ? "fa" : "en");
    },
    toggleSnap() {
      state.snap = !state.snap;
      write(STORAGE.snap, state.snap ? "1" : "0");
      emit("ui");
    },
    toggleSidebar() {
      state.sidebarCollapsed = !state.sidebarCollapsed;
      write(STORAGE.sidebar, state.sidebarCollapsed ? "collapsed" : "expanded");
      emit("ui");
    },
    collapseSidebar() {
      if (state.sidebarCollapsed) return;
      state.sidebarCollapsed = true;
      write(STORAGE.sidebar, "collapsed");
      emit("ui");
    },
    toggleHelp() {
      state.helpOpen = !state.helpOpen;
      emit("ui");
    },
    closeHelp() {
      if (!state.helpOpen) return;
      state.helpOpen = false;
      emit("ui");
    },
    setSpacePan(active) {
      if (state.spacePan === active) return;
      state.spacePan = active;
      emit("ui");
    },

    toggleGrid() {
      api.endGesture();
      const before = snapshot();
      state.showGrid = !state.showGrid;
      write(STORAGE.grid, state.showGrid ? "1" : "0");
      commit(before);
      emit("view");
    },
    toggleAxes() {
      api.endGesture();
      const before = snapshot();
      state.showAxes = !state.showAxes;
      write(STORAGE.axes, state.showAxes ? "1" : "0");
      commit(before);
      emit("view");
    },

    centerOrigin(width, height) {
      state.view.ox = width / 2;
      state.view.oy = height / 2;
    },
    beginGesture() {
      if (!gestureBefore) gestureBefore = snapshot();
    },
    endGesture() {
      if (!gestureBefore) return;
      commit(gestureBefore);
      gestureBefore = null;
      emit("view");
    },
    panBy(dx, dy) {
      state.view.ox += dx;
      state.view.oy += dy;
      emit("view");
    },
    zoomAt(sx, sy, factor) {
      const next = zoomAt(state.view, sx, sy, factor);
      state.view.scale = next.scale;
      state.view.ox = next.ox;
      state.view.oy = next.oy;
      emit("view");
    },
    zoomCenter(width, height, factor) {
      api.beginGesture();
      api.zoomAt(width / 2, height / 2, factor);
      api.endGesture();
    },
    resetView(width, height) {
      api.endGesture();
      const before = snapshot();
      state.view.scale = BASE_SCALE;
      state.view.ox = width / 2;
      state.view.oy = height / 2;
      commit(before);
      emit("view");
    },
    undo() {
      api.endGesture();
      if (!history.past.length) return;
      history.future.push(snapshot());
      apply(history.past.pop());
      emit("view");
    },
    redo() {
      api.endGesture();
      if (!history.future.length) return;
      history.past.push(snapshot());
      apply(history.future.pop());
      emit("view");
    },
    setPointer(pointer) {
      state.pointer = pointer;
      emit("pointer");
    },
  };

  return api;
}
