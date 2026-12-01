import { animate, inView, stagger } from "motion";

/**
 * Shared motion language of the NBA projects: blocks rise in one after another, sections open as
 * they scroll into view, numbers count. Everything is skipped when the visitor asked for reduced
 * motion. Elements marked `data-enter` / `data-reveal` start hidden in CSS (only when JS runs).
 */
export const reducedMotion = window.matchMedia(
  "(prefers-reduced-motion: reduce)",
).matches;

const EASE_OUT: [number, number, number, number] = [0.16, 1, 0.3, 1];

function show(elements: Element[]): void {
  for (const el of elements) (el as HTMLElement).style.opacity = "1";
}

/** Page entrance: every `[data-enter]` element in document order, 70 ms apart. */
export function enterPage(root: ParentNode = document): void {
  const elements = [...root.querySelectorAll("[data-enter]")];
  if (reducedMotion) return show(elements);
  animate(
    elements,
    { opacity: [0, 1], y: [18, 0] },
    {
      duration: 0.7,
      ease: EASE_OUT,
      delay: stagger(0.07, { startDelay: 0.05 }),
    },
  );
}

/** Sections open as they scroll into view (`[data-reveal]`); rows inside follow in a cascade. */
export function revealOnScroll(root: ParentNode = document): void {
  const elements = [
    ...root.querySelectorAll("[data-reveal]:not([data-shown])"),
  ];
  if (reducedMotion) {
    elements.forEach((el) => el.setAttribute("data-shown", ""));
    return show(elements);
  }
  for (const el of elements) {
    inView(
      el,
      () => {
        el.setAttribute("data-shown", "");
        animate(
          el,
          { opacity: [0, 1], y: [24, 0] },
          { duration: 0.7, ease: EASE_OUT },
        );
        cascade(el.querySelectorAll("[data-row]"), 0.15);
      },
      { margin: "0px 0px -8% 0px" },
    );
  }
}

/**
 * Rows fade in one after another. Opacity only: drag-and-drop measures row positions, so rows
 * must not move while they appear.
 */
export function cascade(
  rows: NodeListOf<Element> | Element[],
  startDelay = 0,
): void {
  const list = [...rows].slice(0, 16);
  if (reducedMotion || list.length === 0) return;
  animate(
    list,
    { opacity: [0, 1] },
    { duration: 0.45, ease: "easeOut", delay: stagger(0.035, { startDelay }) },
  );
}

/** Counts the number in `el` from `from` to `to`; integers only. */
export function countTo(
  el: HTMLElement,
  from: number,
  to: number,
  duration = 0.9,
): void {
  if (reducedMotion || from === to) {
    el.textContent = String(to);
    return;
  }
  animate(from, to, {
    duration,
    ease: EASE_OUT,
    onUpdate: (value) => {
      el.textContent = String(Math.round(value));
    },
  });
}

/** A short springy press, e.g. when a side or a star is chosen. */
export function pop(el: Element): void {
  if (reducedMotion) return;
  animate(el, { scale: [1, 1.14, 1] }, { duration: 0.35, ease: "easeOut" });
}

/** Moves a bar or marker smoothly to a new horizontal position (percent of its track). */
export function slideTo(el: HTMLElement, percent: number): void {
  if (reducedMotion) {
    el.style.left = `${percent}%`;
    return;
  }
  animate(
    el,
    { left: `${percent}%` },
    { type: "spring", stiffness: 260, damping: 26 },
  );
}

/** Grows a progress bar to `percent` of its track. */
export function growTo(el: HTMLElement, percent: number): void {
  if (reducedMotion) {
    el.style.width = `${percent}%`;
    return;
  }
  animate(el, { width: `${percent}%` }, { duration: 0.6, ease: EASE_OUT });
}
