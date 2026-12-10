const PATHS = {
  hamburger:
    '<path d="M4 7h16M4 12h16M4 17h16"/>',
  select:
    '<path fill="currentColor" stroke="none" d="M5.2 3.2 5.4 16.4 9.3 12.7 13.6 18.8 15.9 17.5 11.6 11.4 16.6 11.1Z"/>',
  point:
    '<circle cx="12" cy="12" r="6.25"/><circle cx="12" cy="12" r="2.1" fill="currentColor" stroke="none"/>',
  line:
    '<path d="M5 18.5 19 5.5"/><path d="M5 18.5 8.1 17.8M5 18.5 5.7 15.4M19 5.5 15.9 6.2M19 5.5 18.3 8.6"/>',
  segment:
    '<path d="M6.5 16.5 17.5 7.5"/><circle cx="6.5" cy="16.5" r="1.7" fill="currentColor" stroke="none"/><circle cx="17.5" cy="7.5" r="1.7" fill="currentColor" stroke="none"/>',
  ray:
    '<circle cx="6" cy="17" r="1.7" fill="currentColor" stroke="none"/><path d="M6.8 16.3 18.5 6.2"/><path d="M18.5 6.2 15.2 6.8M18.5 6.2 17.6 9.4"/>',
  circle:
    '<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="1.35" fill="currentColor" stroke="none"/>',
  polygon:
    '<path d="M12 3.8 20.2 9.4 17.4 19.2H6.6L3.8 9.4Z"/>',
  pan:
    '<path d="M12 3.5v17M3.5 12h17"/><path d="M12 3.5 9.6 6.1M12 3.5 14.4 6.1M12 20.5 9.6 17.9M12 20.5 14.4 17.9M3.5 12 6.1 9.6M3.5 12 6.1 14.4M20.5 12 17.9 9.6M20.5 12 17.9 14.4"/>',
  midpoint:
    '<path d="M4 12h16"/><circle cx="4.2" cy="12" r="1.45" fill="currentColor" stroke="none"/><circle cx="19.8" cy="12" r="1.45" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="2.15" fill="currentColor" stroke="none"/>',
  intersection:
    '<path d="M5 6.5 19 17.5M19 6.5 5 17.5"/><circle cx="12" cy="12" r="1.9" fill="currentColor" stroke="none"/>',
  perpendicular:
    '<path d="M5 18.5h14M12 18.5V5.5"/><path d="M12 14.5h4v4"/>',
  parallel:
    '<path d="M5 8.5h14M5 15.5h14"/>',
  translate:
    '<path d="M4 12h13.5"/><path d="M13.2 7.2 18.8 12 13.2 16.8"/>',
  rotate:
    '<path d="M19.5 11.5A7.5 7.5 0 1 1 16.2 6"/><path d="M16 3.8v4.2h4.2"/>',
  reflect:
    '<path d="M12 3.5v17"/><path d="M9 8.2 4.5 12 9 15.8"/><path d="M15 8.2 19.5 12 15 15.8"/>',
  scale:
    '<path d="M9 4.5H4.5V9M15 19.5h4.5V15"/><path d="M4.5 4.5 10 10M19.5 19.5 14 14"/>',
  distance:
    '<path d="M4.5 16.5h15M4.5 16.5v-2.6M19.5 16.5v-2.6"/><circle cx="7.5" cy="8.2" r="1.45" fill="currentColor" stroke="none"/><circle cx="16.5" cy="8.2" r="1.45" fill="currentColor" stroke="none"/><path d="M7.5 8.2h9"/>',
  angle:
    '<path d="M5.5 18.2h13"/><path d="M5.5 18.2 16.8 7.4"/><path d="M10.6 18.2a5 5 0 0 1 3.6-4.8"/>',
  area:
    '<rect x="5.5" y="5.5" width="13" height="13"/>',
  coordinates:
    '<circle cx="12" cy="12" r="5.5"/><path d="M12 2.8v3.1M12 18.1v3.1M2.8 12h3.1M18.1 12h3.1"/>',
  geometry:
    '<path d="M4.8 19 12 5.2 19.2 19Z"/>',
  pencil:
    '<path d="M4.2 19.8 5.6 15 16.2 4.4l3.6 3.6L9.2 18.6Z"/><path d="m14.2 6.4 3.6 3.6"/>',
  transform:
    '<path d="M19 8.2A7 7 0 1 1 15.8 5"/><path d="M15.2 2.8v4h4"/>',
  measure:
    '<path d="M4 16.5h16"/><path d="M6 16.5v-2.2M9.5 16.5V12M13 16.5v-2.2M16.5 16.5V12M18.5 16.5v-2.2"/>',
  gear:
    '<circle cx="12" cy="12" r="3"/><path d="M12 3.2v2.2M12 18.6v2.2M3.2 12h2.2M18.6 12h2.2M5.8 5.8l1.6 1.6M16.6 16.6l1.6 1.6M18.2 5.8l-1.6 1.6M7.4 16.6l-1.6 1.6"/>',
  language:
    '<circle cx="12" cy="12" r="8"/><path d="M4 12h16"/><path d="M12 4c2.2 2.2 3.3 4.8 3.3 8s-1.1 5.8-3.3 8c-2.2-2.2-3.3-4.8-3.3-8s1.1-5.8 3.3-8Z"/>',
  snap:
    '<path d="M8 14.5V8.5h8v6"/><path d="M6.5 14.5h11"/><circle cx="12" cy="8.5" r="1.3" fill="currentColor" stroke="none"/>',
  undo:
    '<path d="M8 7.5 4.5 11 8 14.5"/><path d="M5 11h9.2a4.8 4.8 0 1 1 0 9.6H11"/>',
  redo:
    '<path d="M16 7.5 19.5 11 16 14.5"/><path d="M19 11H9.8a4.8 4.8 0 1 0 0 9.6H13"/>',
  zoomIn:
    '<circle cx="10.5" cy="10.5" r="5.5"/><path d="M14.6 14.6 19.2 19.2M10.5 8.2v4.6M8.2 10.5h4.6"/>',
  zoomOut:
    '<circle cx="10.5" cy="10.5" r="5.5"/><path d="M14.6 14.6 19.2 19.2M8.2 10.5h4.6"/>',
  reset:
    '<path d="M9 4.5H4.5V9M15 4.5h4.5V9M19.5 15v4.5H15M9 19.5H4.5V15"/><circle cx="12" cy="12" r="2"/>',
  grid:
    '<rect x="4.5" y="4.5" width="15" height="15"/><path d="M4.5 9.5h15M4.5 14.5h15M9.5 4.5v15M14.5 4.5v15"/>',
  axes:
    '<path d="M4.5 19.5V6.2M4.5 19.5H18"/><path d="M4.5 6.2 2.9 8M4.5 6.2 6.1 8M18 19.5l-1.8-1.6M18 19.5l-1.6 1.6"/><circle cx="4.5" cy="19.5" r="1.15" fill="currentColor" stroke="none"/>',
  help:
    '<circle cx="12" cy="12" r="8"/><path d="M9.4 9.6a2.6 2.6 0 0 1 4.3 1.9c0 1.6-2.2 1.9-2.2 3.3"/><circle cx="11.6" cy="16.8" r="0.8" fill="currentColor" stroke="none"/>',
  close:
    '<path d="M6 6 18 18M18 6 6 18"/>',
};

export function icon(name) {
  const body = PATHS[name] ?? PATHS.point;
  return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;
}

export function logo() {
  return `<svg class="brand-mark" viewBox="0 0 24 24" aria-hidden="true">
    <path d="M4 18.5h16" stroke="#9297A1" stroke-width="1.3" fill="none"/>
    <path d="M12 18.5V4.2" stroke="#9297A1" stroke-width="1.3" fill="none"/>
    <path d="M12 18.5 19.2 8" stroke="#FF8A24" stroke-width="1.7" fill="none" stroke-linecap="round"/>
    <circle cx="12" cy="18.5" r="1.7" fill="#FF8A24"/>
    <circle cx="19.2" cy="8" r="1.45" fill="#F2F2F2"/>
  </svg>`;
}
