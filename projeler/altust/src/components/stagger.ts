import type { CSSProperties } from "react";

/**
 * Stagger index for an `.anim-gel` element (globals.css): each step starts 80 ms after the
 * previous one. Plain module so server components can call it.
 */
export function stagger(index: number): CSSProperties {
  return { "--i": index } as CSSProperties;
}
