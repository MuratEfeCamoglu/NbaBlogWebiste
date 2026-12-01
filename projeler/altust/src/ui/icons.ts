import { svg } from "@/ui/dom";

/** Stroke icons (24×24 grid), drawn in the current text colour. */
const stroke = (paths: string, size = 18, width = 2.4) =>
  svg(
    `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths}</svg>`,
  );

export const icon = {
  arrowRight: () => stroke('<path d="M5 12h14M13 6l6 6-6 6"/>'),
  arrowLeft: () => stroke('<path d="M19 12H5M11 6l-6 6 6 6"/>'),
  chevronUp: (size = 16) => stroke('<path d="M6 15l6-6 6 6"/>', size, 3),
  chevronDown: (size = 16) => stroke('<path d="M6 9l6 6 6-6"/>', size, 3),
  download: () => stroke('<path d="M12 4v11M7 11l5 5 5-5M5 20h14"/>'),
  share: () =>
    stroke(
      '<path d="M12 15V3M7 8l5-5 5 5M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/>',
    ),
  close: () => stroke('<path d="M6 6l12 12M18 6L6 18"/>', 20),
  warn: (size = 18) =>
    stroke(
      '<path d="M12 3.5L2.5 20h19L12 3.5z"/><path d="M12 10v4.5"/><path d="M12 17.4v.1"/>',
      size,
      2.2,
    ),
  check: (size = 22) =>
    stroke(
      '<circle cx="12" cy="12" r="9"/><path d="M8 12.3l2.7 2.7L16 9.5"/>',
      size,
      2,
    ),
  lock: () =>
    stroke(
      '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
      18,
      2,
    ),
  grip: () =>
    svg(
      '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor"><circle cx="9" cy="6" r="1.7"/><circle cx="15" cy="6" r="1.7"/><circle cx="9" cy="12" r="1.7"/><circle cx="15" cy="12" r="1.7"/><circle cx="9" cy="18" r="1.7"/><circle cx="15" cy="18" r="1.7"/></svg>',
    ),
};

const STAR_PATH =
  "M12 2.8l2.83 5.73 6.33.92-4.58 4.46 1.08 6.3L12 17.24l-5.66 2.97 1.08-6.3-4.58-4.46 6.33-.92z";

/** A confidence star, filled when `on`. */
export function star(on: boolean, size = 22): SVGSVGElement {
  return svg(
    `<svg width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true"><path d="${STAR_PATH}" fill="${on ? "currentColor" : "none"}" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>`,
  );
}
