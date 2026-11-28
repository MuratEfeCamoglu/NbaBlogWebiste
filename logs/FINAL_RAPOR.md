# FINAL RAPOR — NBA Üçlük Devrimi

Tarih: 2026-11-28

## 1. Özet

Proje, PPG tahmininden (K-026) 2000-01 → 2025-26 NBA üçlük devrimini anlatan bir analize
dönüştürüldü: `data/raw/` önbelleğindeki 12.810 oyuncu-sezondan lig geneli şut matematiği,
oyuncu hacmi, KMeans oyuncu tipleri ve TS% / 2P% için açıklayıcı LightGBM + SHAP; hepsi
`notebooks/ucluk_devrimi.ipynb`'de anlatılıyor ve `site/index.html`'de sunuluyor. Ana bulgular:
şutların üçlük payı %17,0 → %41,5, lig üçlük isabeti %34,7-%36,7 bandında kaldı, 2021-22,
2022-23, 2024-25 ve 2025-26'da ikilik şut başına getiride üçlüğü yakaladı ya da geçti;
"3-and-D / spot-up" tipi %20,1 → %51,7. LightGBM doğrulamada Ridge'i ve eğitim ortalamasını
yeniyor (TS% MAE 0,0353 / 0,0388 / 0,0536; 2P% 0,0476 / 0,0525 / 0,0731); tek seferlik testte
MAE'de Ridge biraz önde (TS% 0,0377 / 0,0379; 2P% 0,0519 / 0,0530), RMSE ve R²'de LightGBM önde.
Sezon yılı en büyük SHAP payını taşıyor (TS% %28, 2P% %36); 3PAr modele göre TS% ile pozitif,
2P% ile hafif negatif ilişkili. Sonuçlar ilişkisel, nedensel değil.

## 2. Kapı kanıtları (son iterasyon, 2026-11-28)

- **Temiz durum:** `reports/` (figures ve `test_kullanildi.flag` dahil), `site/index.html` ve
  `data/processed/` silindi; `data/raw/` (53 dosya) dokunulmadı (K-034).
- **`./make hepsi`** → exit 0, 56 sn: `veri` (12.810 satır birleştirildi) → `notebook`
  (nbconvert, yerinde) → `site` ("26 sezon, 4 tip"; `anlati_kontrol` geçti).
- **Çıktı karşılaştırması:** `git diff` → `reports/` altındaki tüm CSV/JSON/PNG ve bayrak ile
  `site/index.html` commit edilmiş sürümle **bayt düzeyinde aynı**; notebook'ta yalnızca 21 kod
  hücresinin çalıştırma zaman damgaları değişti; `data/processed/birlesik_ham.csv` yalnızca
  çalışma kopyası satır sonu (CRLF) farkı, içerik aynı.
- **`./make test-tam`**: 71 passed / 71 (0 başarısız, 0 hata), 43 sn.
- `./make test` 52 passed (19 deselected) · `./make test-veri` 17 passed.
- **`./make lint`** (ruff): All checks passed.
- **K5:** her iki hedefte `"alarm": false` (doğrulama R² 0,352 ve 0,321).
- **K8:** bayrak her hedef için tek parametre kümesi içeriyor; test yalnızca
  `test_degerlendir` ile kullanıldı (geliştirme sırasındaki tek geçici çalıştırma K-033'te açıklandı).
- **K9:** commit edilen dosyalarda ve notebook çıktılarında `C:\Users` / `C:/Users` yok;
  `git push` yapılmadı; proje dışı dosya değiştirilmedi (geçici dosyalar oturum scratchpad'inde).

## 3. KISMİ maddeler

Yok. Not: K7'nin hedefi (LightGBM baseline'ları yener) doğrulamada sağlandı; testte MAE'de Ridge
biraz önde. Bu bir bulgu olarak notebook, site ve README'de açıkça yazıldı; yorumlama modeli
K-029 gereği LightGBM kaldı.

## 4. Önemli kararlar (KARARLAR.md)

1. **K-026 — Pivot:** PPG tahmini kullanıcı kararıyla kaldırıldı; soru üçlük devriminin verime,
   lige ve oyunun matematiğine etkisi oldu. `data/raw/` ve veri toplama korundu.
2. **K-027 — OFF_RATING hedef değil:** sahadaki takım reytingi oyuncu verimi değildir; ikinci
   hedef üçlükle mekanik bağı olmayan 2P% oldu (TS%'nin üçlüğü tanım gereği ödüllendirmesini dengeler).
3. **K-028 — Hücum paydası:** takım maç sayısı veride olmadığı için oranlar
   `FGA − OREB + TOV + 0,44 × FTA` hücum tahminine bölünür; tempo gösterilmez.
4. **K-029 — Sabit yorumlama modeli:** LightGBM sonuca göre değiştirilmez; test bir kez, sonra
   SHAP / kısmi bağımlılık / karşı-olgusal için tüm yıllarda yeniden eğitim (sezon yılı kayması).
5. **K-031 — k = 4 kabul:** silüetin seçtiği k aralığın alt sınırında ve beklenen "üçlük atan uzun"
   tipi yok; sonuç zorlanmadı, kümelerin betimsel olduğu raporlandı.

## 5. Kullanıcının yapacakları

- README, notebook (`notebooks/ucluk_devrimi.ipynb`) ve siteyi (`site/index.html`) gözden geçirmek.
- (İsteğe bağlı) GitHub deposunu yeniden adlandırmak; o zaman `config.yaml` → `site.notebook_url`
  güncellenip `make site` çalıştırılmalı.
- `git push` yapıp Vercel'de yeniden dağıtmak ve yayın adresini README'deki "Web sitesi"
  bölümüne yazmak (ajan push yapmadı).
