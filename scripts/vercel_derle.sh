#!/usr/bin/env bash
# K-057: Üç site tek Vercel projesinden yayınlanır (kök dizin site/).
# Vercel derlemesinde Fantezi'nin commit edilmiş çıktısını ve Alt/Üst'ün Vite derlemesini
# site/fantezi/ ve site/altust/ altına koyar. Yerelde de çalışır; bu iki klasör git'e girmez.
set -euo pipefail

SITE="$(cd "$(dirname "$0")/../site" && pwd)"
KOK="$(dirname "$SITE")"

rm -rf "$SITE/fantezi" "$SITE/altust"

echo "Fantezi: projeler/fantezi/output/site -> site/fantezi"
cp -r "$KOK/projeler/fantezi/output/site" "$SITE/fantezi"

echo "Alt/Ust: npm ci + vite build -> site/altust"
(cd "$KOK/projeler/altust" && npm ci --no-audit --no-fund && npm run build)
cp -r "$KOK/projeler/altust/dist/altust" "$SITE/altust"

test -f "$SITE/fantezi/index.html"
test -f "$SITE/altust/index.html"
echo "Tamam: site/fantezi ve site/altust hazir"
