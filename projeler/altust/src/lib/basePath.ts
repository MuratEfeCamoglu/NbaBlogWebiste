/** Uygulamanın yayınlandığı alt yol (next.config.ts → `basePath`). Testlerde boş metindir. */
export const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH ?? "";

/** `public/` altındaki bir varlığın tarayıcıdaki yolu: `next/image` ve `new Image()` basePath'i
 * kendiliğinden eklemez. */
export function assetPath(path: string): string {
  return `${BASE_PATH}${path}`;
}
