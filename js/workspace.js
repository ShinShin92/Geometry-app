/**
 * Cartesian workspace renderer.
 * Draws the view only: grid, axes, and cursor feedback.
 * Geometric construction is left to the calculation engine.
 */

import {
  BASE_SCALE,
  formatTick,
  gridStep,
  screenToWorld,
  snapToStep,
  worldToScreen,
} from "./view-math.js";
import { getTool } from "./tools.js";

export function mountWorkspace(stage, canvas, state) {
  const ctx = canvas.getContext("2d");
  let cssWidth = 1;
  let cssHeight = 1;
  let dpr = 1;
  let centered = false;
  let panning = null;
  let pointers = new Map();
  let pinch = null;
  let wheelTimer = 0;
  let frame = 0;

  function size() {
    return { w: cssWidth, h: cssHeight };
  }

  function scheduleDraw() {
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      draw();
    });
  }

  function resize() {
    const rect = stage.getBoundingClientRect();
    cssWidth = Math.max(1, Math.round(rect.width));
    cssHeight = Math.max(1, Math.round(rect.height));
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.max(1, Math.round(cssWidth * dpr));
    canvas.height = Math.max(1, Math.round(cssHeight * dpr));
    if (!centered && cssWidth > 1 && cssHeight > 1) {
      state.centerOrigin(cssWidth, cssHeight);
      centered = true;
    }
    draw();
  }

  function localPoint(event) {
    const rect = canvas.getBoundingClientRect();
    return {
      x: event.clientX - rect.left,
      y: event.clientY - rect.top,
    };
  }

  function publishPointer(sx, sy) {
    const world = screenToWorld(state.data.view, sx, sy);
    const step = gridStep(state.data.view.scale);
    const snapped = state.data.snap
      ? { x: snapToStep(world.x, step), y: snapToStep(world.y, step) }
      : world;
    state.setPointer({ sx, sy, world, snapped, inside: true });
  }

  function updateCursor() {
    if (panning) {
      stage.dataset.cursor = "grabbing";
      return;
    }
    if (state.data.spacePan) {
      stage.dataset.cursor = "grab";
      return;
    }
    const tool = getTool(state.data.tool);
    stage.dataset.cursor = tool?.mode === "view" ? (tool.id === "coordinates" ? "crosshair" : "grab") : "crosshair";
  }

  function drawArrow(x, y, angle) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle);
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(-8, -3.4);
    ctx.lineTo(-8, 3.4);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  function draw() {
    const { view, showGrid, showAxes, snap, tool, pointer } = state.data;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, cssWidth, cssHeight);
    ctx.fillStyle = "#101114";
    ctx.fillRect(0, 0, cssWidth, cssHeight);

    const step = gridStep(view.scale);
    const majorEvery = 5;
    const isMajor = (index) => ((index % majorEvery) + majorEvery) % majorEvery === 0;
    const x0 = screenToWorld(view, 0, 0).x;
    const x1 = screenToWorld(view, cssWidth, 0).x;
    const yTop = screenToWorld(view, 0, 0).y;
    const yBot = screenToWorld(view, 0, cssHeight).y;
    const iStart = Math.floor(Math.min(x0, x1) / step) - 1;
    const iEnd = Math.ceil(Math.max(x0, x1) / step) + 1;
    const jStart = Math.floor(Math.min(yTop, yBot) / step) - 1;
    const jEnd = Math.ceil(Math.max(yTop, yBot) / step) + 1;

    if (showGrid) {
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (let i = iStart; i <= iEnd; i += 1) {
        if (isMajor(i)) continue;
        const sx = Math.round(view.ox + i * step * view.scale) + 0.5;
        ctx.moveTo(sx, 0);
        ctx.lineTo(sx, cssHeight);
      }
      for (let j = jStart; j <= jEnd; j += 1) {
        if (isMajor(j)) continue;
        const sy = Math.round(view.oy - j * step * view.scale) + 0.5;
        ctx.moveTo(0, sy);
        ctx.lineTo(cssWidth, sy);
      }
      ctx.strokeStyle = "#2A2D36";
      ctx.stroke();

      ctx.beginPath();
      for (let i = iStart; i <= iEnd; i += 1) {
        if (!isMajor(i)) continue;
        if (showAxes && i === 0) continue;
        const sx = Math.round(view.ox + i * step * view.scale) + 0.5;
        ctx.moveTo(sx, 0);
        ctx.lineTo(sx, cssHeight);
      }
      for (let j = jStart; j <= jEnd; j += 1) {
        if (!isMajor(j)) continue;
        if (showAxes && j === 0) continue;
        const sy = Math.round(view.oy - j * step * view.scale) + 0.5;
        ctx.moveTo(0, sy);
        ctx.lineTo(cssWidth, sy);
      }
      ctx.strokeStyle = "#454B58";
      ctx.stroke();
    }

    if (showAxes) {
      ctx.strokeStyle = "#FF8A24";
      ctx.fillStyle = "#FF8A24";
      ctx.lineWidth = 1.25;
      const yAxis = Math.round(view.oy) + 0.5;
      const xAxis = Math.round(view.ox) + 0.5;
      ctx.beginPath();
      if (yAxis >= -1 && yAxis <= cssHeight + 1) {
        ctx.moveTo(0, yAxis);
        ctx.lineTo(cssWidth, yAxis);
      }
      if (xAxis >= -1 && xAxis <= cssWidth + 1) {
        ctx.moveTo(xAxis, 0);
        ctx.lineTo(xAxis, cssHeight);
      }
      ctx.stroke();

      if (yAxis >= 8 && yAxis <= cssHeight - 8) drawArrow(cssWidth - 10, view.oy, 0);
      if (xAxis >= 8 && xAxis <= cssWidth - 8) drawArrow(view.ox, 10, -Math.PI / 2);

      ctx.font = "12px Segoe UI, Tahoma, sans-serif";
      ctx.fillStyle = "#FF8A24";
      ctx.textAlign = "left";
      ctx.textBaseline = "bottom";
      const xLabelY = Math.min(cssHeight - 6, Math.max(14, view.oy - 6));
      ctx.fillText("X", cssWidth - 18, xLabelY);
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      const yLabelX = Math.min(cssWidth - 16, Math.max(6, view.ox + 6));
      ctx.fillText("Y", yLabelX, 6);

      if (view.ox > 18 && view.ox < cssWidth - 8 && view.oy > 8 && view.oy < cssHeight - 18) {
        ctx.beginPath();
        ctx.arc(view.ox, view.oy, 3.2, 0, Math.PI * 2);
        ctx.fill();
        ctx.font = "11px Segoe UI, Tahoma, sans-serif";
        ctx.textAlign = "right";
        ctx.textBaseline = "top";
        ctx.fillText("0", view.ox - 6, view.oy + 5);
      }

      const majorPx = step * majorEvery * view.scale;
      if (majorPx >= 56) {
        ctx.font = "11px Segoe UI, Tahoma, sans-serif";
        ctx.fillStyle = "#9297A1";
        for (let i = iStart; i <= iEnd; i += 1) {
          if (!isMajor(i) || i === 0) continue;
          const world = i * step;
          const sx = view.ox + world * view.scale;
          if (sx < 28 || sx > cssWidth - 28) continue;
          let sy = view.oy + 6;
          ctx.textAlign = "center";
          ctx.textBaseline = "top";
          if (sy < 4) sy = 4;
          if (sy > cssHeight - 16) {
            sy = cssHeight - 4;
            ctx.textBaseline = "bottom";
          }
          ctx.fillText(formatTick(world), sx, sy);
        }
        for (let j = jStart; j <= jEnd; j += 1) {
          if (!isMajor(j) || j === 0) continue;
          const world = j * step;
          const sy = view.oy - world * view.scale;
          if (sy < 16 || sy > cssHeight - 16) continue;
          let sx = view.ox - 6;
          ctx.textAlign = "right";
          ctx.textBaseline = "middle";
          if (sx < 36) {
            sx = 6;
            ctx.textAlign = "left";
          }
          if (sx > cssWidth - 8) {
            sx = cssWidth - 6;
            ctx.textAlign = "right";
          }
          ctx.fillText(formatTick(world), sx, sy);
        }
      }
    } else if (showGrid && view.ox > 10 && view.ox < cssWidth - 10 && view.oy > 10 && view.oy < cssHeight - 10) {
      ctx.fillStyle = "#9297A1";
      ctx.font = "11px Segoe UI, Tahoma, sans-serif";
      ctx.textAlign = "right";
      ctx.textBaseline = "top";
      ctx.fillText("0", view.ox - 6, view.oy + 5);
    }

    if (pointer?.inside && tool === "coordinates") {
      ctx.save();
      ctx.strokeStyle = "rgba(255, 138, 36, 0.4)";
      ctx.lineWidth = 1;
      ctx.setLineDash([4, 4]);
      ctx.beginPath();
      ctx.moveTo(pointer.sx + 0.5, 0);
      ctx.lineTo(pointer.sx + 0.5, cssHeight);
      ctx.moveTo(0, pointer.sy + 0.5);
      ctx.lineTo(cssWidth, pointer.sy + 0.5);
      ctx.stroke();
      ctx.restore();
    }

    if (snap && pointer?.inside) {
      const marker = worldToScreen(view, pointer.snapped.x, pointer.snapped.y);
      ctx.strokeStyle = "#FF8A24";
      ctx.lineWidth = 1.25;
      ctx.beginPath();
      ctx.moveTo(marker.x - 6, marker.y);
      ctx.lineTo(marker.x + 6, marker.y);
      ctx.moveTo(marker.x, marker.y - 6);
      ctx.lineTo(marker.x, marker.y + 6);
      ctx.stroke();
    }

    updateCursor();
  }

  function canLeftPan() {
    if (state.data.spacePan) return true;
    return getTool(state.data.tool)?.mode === "view";
  }

  stage.addEventListener("pointerdown", (event) => {
    if (event.target !== canvas && event.target !== stage) return;
    canvas.focus({ preventScroll: true });
    const point = localPoint(event);
    const mouse = event.pointerType === "mouse";
    if (mouse && event.button === 0 && !canLeftPan()) return;
    if (mouse && event.button > 2) return;

    stage.setPointerCapture?.(event.pointerId);
    pointers.set(event.pointerId, point);
    state.beginGesture();

    if (pointers.size === 1) {
      panning = { id: event.pointerId, x: point.x, y: point.y };
      pinch = null;
    } else if (pointers.size === 2) {
      panning = null;
      const pts = [...pointers.values()];
      pinch = {
        dist: Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y) || 1,
      };
    }
    updateCursor();
  });

  stage.addEventListener("pointermove", (event) => {
    const point = localPoint(event);
    if (!pointers.has(event.pointerId)) {
      if (point.x >= 0 && point.y >= 0 && point.x <= cssWidth && point.y <= cssHeight) {
        publishPointer(point.x, point.y);
      }
      return;
    }
    pointers.set(event.pointerId, point);
    publishPointer(point.x, point.y);

    if (pointers.size >= 2 && pinch) {
      const pts = [...pointers.values()];
      const dist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y) || 1;
      const midX = (pts[0].x + pts[1].x) / 2;
      const midY = (pts[0].y + pts[1].y) / 2;
      state.zoomAt(midX, midY, dist / pinch.dist);
      pinch.dist = dist;
      return;
    }

    if (panning && panning.id === event.pointerId) {
      state.panBy(point.x - panning.x, point.y - panning.y);
      panning.x = point.x;
      panning.y = point.y;
    }
  });

  function endPointer(event) {
    if (!pointers.has(event.pointerId)) return;
    pointers.delete(event.pointerId);
    if (pointers.size === 0) {
      panning = null;
      pinch = null;
      state.endGesture();
      updateCursor();
      return;
    }
    if (pointers.size === 1) {
      const [id, point] = [...pointers.entries()][0];
      panning = { id, x: point.x, y: point.y };
      pinch = null;
    }
  }

  stage.addEventListener("pointerup", endPointer);
  stage.addEventListener("pointercancel", endPointer);
  stage.addEventListener("pointerleave", () => {
    if (pointers.size === 0) state.setPointer(null);
  });

  stage.addEventListener(
    "wheel",
    (event) => {
      if (event.target.closest("#shortcuts")) return;
      event.preventDefault();
      const point = localPoint(event);
      const delta = Math.min(80, Math.max(-80, event.deltaY));
      let factor = Math.exp(-delta * 0.0016);
      factor = Math.min(1.25, Math.max(1 / 1.25, factor));
      state.beginGesture();
      state.zoomAt(point.x, point.y, factor);
      window.clearTimeout(wheelTimer);
      wheelTimer = window.setTimeout(() => state.endGesture(), 160);
    },
    { passive: false },
  );

  canvas.addEventListener("contextmenu", (event) => event.preventDefault());
  canvas.addEventListener("dblclick", (event) => {
    const point = localPoint(event);
    state.beginGesture();
    state.panBy(cssWidth / 2 - point.x, cssHeight / 2 - point.y);
    state.endGesture();
    publishPointer(cssWidth / 2, cssHeight / 2);
  });

  const observer = new ResizeObserver(() => resize());
  observer.observe(stage);
  resize();

  state.subscribe((type) => {
    if (type === "pointer") {
      if (state.data.snap || state.data.tool === "coordinates") scheduleDraw();
      return;
    }
    if (type === "ui") updateCursor();
    scheduleDraw();
  });

  return {
    size,
    draw,
    resize,
    get scale() {
      return state.data.view.scale;
    },
    baseScale: BASE_SCALE,
  };
}
