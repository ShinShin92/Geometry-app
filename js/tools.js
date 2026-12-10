/** Tool catalog for the sidebar. Pending tools are placeholders for the geometry engine. */

export const GROUPS = [
  {
    id: "geometry",
    label: "group.geometry",
    icon: "geometry",
    items: [
      { id: "select", icon: "select", label: "tool.select", mode: "view", shortcut: "V", hint: "status.select" },
      { id: "point", icon: "point", label: "tool.point", mode: "pending", shortcut: "P" },
      { id: "line", icon: "line", label: "tool.line", mode: "pending", shortcut: "L" },
      { id: "segment", icon: "segment", label: "tool.segment", mode: "pending", shortcut: "S" },
      { id: "ray", icon: "ray", label: "tool.ray", mode: "pending", shortcut: "R" },
      { id: "circle", icon: "circle", label: "tool.circle", mode: "pending", shortcut: "C" },
      { id: "polygon", icon: "polygon", label: "tool.polygon", mode: "pending", shortcut: "N" },
    ],
  },
  {
    id: "drawing",
    label: "group.drawing",
    icon: "pencil",
    items: [
      { id: "pan", icon: "pan", label: "tool.pan", mode: "view", shortcut: "H", hint: "status.pan" },
      { id: "midpoint", icon: "midpoint", label: "tool.midpoint", mode: "pending" },
      { id: "intersection", icon: "intersection", label: "tool.intersection", mode: "pending" },
      { id: "perpendicular", icon: "perpendicular", label: "tool.perpendicular", mode: "pending" },
      { id: "parallel", icon: "parallel", label: "tool.parallel", mode: "pending" },
    ],
  },
  {
    id: "transform",
    label: "group.transform",
    icon: "transform",
    items: [
      { id: "translate", icon: "translate", label: "tool.translate", mode: "pending" },
      { id: "rotate", icon: "rotate", label: "tool.rotate", mode: "pending" },
      { id: "reflect", icon: "reflect", label: "tool.reflect", mode: "pending" },
      { id: "scale", icon: "scale", label: "tool.scale", mode: "pending" },
    ],
  },
  {
    id: "measure",
    label: "group.measure",
    icon: "measure",
    items: [
      { id: "distance", icon: "distance", label: "tool.distance", mode: "pending" },
      { id: "angle", icon: "angle", label: "tool.angle", mode: "pending" },
      { id: "area", icon: "area", label: "tool.area", mode: "pending" },
      { id: "coordinates", icon: "coordinates", label: "tool.coordinates", mode: "view", shortcut: "K", hint: "status.coordinates" },
    ],
  },
];

const BY_ID = new Map();
for (const group of GROUPS) {
  for (const item of group.items) BY_ID.set(item.id, item);
}

export function getTool(id) {
  return BY_ID.get(id) ?? null;
}

export function toolForKey(key) {
  const wanted = key.toLowerCase();
  for (const item of BY_ID.values()) {
    if (item.shortcut && item.shortcut.toLowerCase() === wanted) return item;
  }
  return null;
}
