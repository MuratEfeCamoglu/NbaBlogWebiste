/** The path the site is served under (vite.config.ts → `base`), without the trailing slash. */
export const BASE_PATH = (import.meta.env?.BASE_URL ?? "/").replace(/\/$/, "");

/** Browser path of a file in `public/` or of a page, e.g. `assetPath("/logos/BOS.png")`. */
export function assetPath(path: string): string {
  return `${BASE_PATH}${path}`;
}
