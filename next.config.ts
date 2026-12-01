import type { NextConfig } from "next";

/**
 * Uygulama `/altust` alt yolunda yayınlanır. Böylece nba-ppg-tahmin.vercel.app sitesi
 * `/altust/*` isteklerini Vercel rewrite ile bu projeye iletip aynı alan adı altında sunabilir.
 * Değer derleme anında istemci paketine gömülür; `next/image` ve elle yazılan varlık yolları
 * için `NEXT_PUBLIC_BASE_PATH` olarak da verilir (bkz. src/lib/basePath.ts).
 */
const BASE_PATH = "/altust";

const nextConfig: NextConfig = {
  basePath: BASE_PATH,
  env: { NEXT_PUBLIC_BASE_PATH: BASE_PATH },
  async redirects() {
    return [
      // Eski adresler (kök ve /siralama gibi) yeni alt yola yönlenir; paylaşılmış bağlantılar kırılmaz.
      {
        source: "/",
        destination: BASE_PATH,
        basePath: false,
        permanent: false,
      },
      {
        source: "/:path((?!altust(?:/|$)).+)",
        destination: `${BASE_PATH}/:path`,
        basePath: false,
        permanent: false,
      },
    ];
  },
};

export default nextConfig;
