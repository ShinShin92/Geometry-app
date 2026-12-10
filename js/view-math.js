/** View transforms for the Cartesian workspace. No geometric constructions. */

export const BASE_SCALE = 48;
export const MIN_SCALE = 2;
export const MAX_SCALE = 480;

export function clampScale(scale) {
  return Math.min(MAX_SCALE, Math.max(MIN_SCALE, scale));
}

export function screenToWorld(view, sx, sy) {
  return {
    x: (sx - view.ox) / view.scale,
    y: (view.oy - sy) / view.scale,
  };
}

export function worldToScreen(view, x, y) {
  return {
    x: view.ox + x * view.scale,
    y: view.oy - y * view.scale,
  };
}

/** Keep the world point under (sx, sy) fixed while scaling. */
export function zoomAt(view, sx, sy, factor) {
  const scale = clampScale(view.scale * factor);
  const world = screenToWorld(view, sx, sy);
  return {
    scale,
    ox: sx - world.x * scale,
    oy: sy + world.y * scale,
  };
}

/**
 * Minor grid step in world units.
 * Targets roughly 40px between minor lines and lands on 1, 2, 5 × 10^n.
 */
export function gridStep(pxPerUnit) {
  const raw = 40 / Math.max(pxPerUnit, 1e-6);
  const exp = Math.floor(Math.log10(raw));
  const base = 10 ** exp;
  const mantissa = raw / base;
  let nice = 10;
  if (mantissa <= 1) nice = 1;
  else if (mantissa <= 2) nice = 2;
  else if (mantissa <= 5) nice = 5;
  return nice * base;
}

export function snapToStep(value, step) {
  if (!step) return value;
  return Math.round(value / step) * step;
}

export function formatCoord(value) {
  if (!Number.isFinite(value)) return "—";
  const abs = Math.abs(value);
  if (abs >= 10000) return value.toExponential(2);
  if (abs >= 100) return value.toFixed(1);
  return (Math.round(value * 100) / 100).toFixed(2);
}

export function formatTick(value) {
  if (!Number.isFinite(value)) return "";
  const rounded = Math.round(value * 1000) / 1000;
  if (Object.is(rounded, -0)) return "0";
  if (Math.abs(rounded) >= 1000) return rounded.toFixed(0);
  if (Number.isInteger(rounded)) return String(rounded);
  return String(rounded);
}
