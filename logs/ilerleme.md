# İlerleme Günlüğü

## 2026-10-04 — Faz 0, döngü 1
Yapılan: klasör yapısı, git init, Python 3.12 venv, requirements (sabit sürümler), config.yaml, Makefile + mini_make.py/./make/make.bat, src iskeleti, conftest + test_duman · Kapılar: K1 ✅ (make kur exit 0) K2 ✅ (13 passed) K3 ✅ (ruff temiz) K9 ✅ · Sonraki: Faz 1 veri toplama.

## 2026-10-04 — Faz 1, döngü 1
Yapılan: veri_topla.py (önbellek + 5 deneme üstel geri çekilme, timeout 60), hedef.py, test_hedef/test_veri_topla/test_veri; 52 önbellek dosyası çekildi (API hatası yok) · Kapılar: K1 ✅ make veri exit 0 · K2 ✅ make test 22 passed, make test-veri 13 passed · K3 ✅ · K4 ✅ · K10 ✅ (oyuncu_sezon.csv 12.810 satır, 26 yıl) · Sonraki: Faz 2 EDA.

## 2026-10-04 — Faz 2, döngü 1
Yapılan: eda.py (delta yaş eğrisi, ortalamaya dönüş, ardışık korelasyon, hayatta kalma tablosu), test_eda.py; tepe_yas KeyError düzeltildi (kümülatif fonksiyon içinde hesaplanıyor) · Kapılar: make eda ✅ · make test 26 passed · make test-veri 13 passed · lint ✅ · K10 ✅ · tepe yaş 27 ✅ · Sonraki: Faz 3 öznitelik.

## 2026-10-04 — Faz 3, döngü 1
Yapılan: oznitelik.py (26 öznitelik), test_oznitelik.py (7), test_sizinti.py (2) · Kapılar: make oznitelik ✅ · test_sizinti+test_oznitelik 9 passed · make test 35 passed · make test-veri 13 passed · lint ✅ (1 uzun satır düzeltildi) · K5 ✅ · Sonraki: Faz 4.

## 2026-10-04 — Faz 4, döngü 1-2
Yapılan: bolme.py, baseline.py, degerlendir.py (koruma bayrağı), model.py (ızgara, seçim, quantile, yeniden_egit); testler test_bolme/test_baseline/test_koruma/test_model. Döngü 2: RF paralel tahmin determinizmi düzeltildi (K-014). Seçim test öncesi commit edildi; test seti bir kez kullanıldı · Kapılar: make egit ✅ · make test 51 passed (2 kez) · make test-veri 13 passed · lint ✅ · K6 ✅ · K7 ✅ (Ridge 2,244 < naif 2,381 < Marcel 2,471) · K8 ✅ (bayrak: ridge α=0,1) · alarm yok · Sonraki: Faz 5.

## 2026-10-04 — Faz 5, döngü 1-2
Yapılan: yorumla.py (SHAP, yaş kısmi bağımlılığı, hata tabloları, kısa sezon geriye testi, en büyük 10 hata), test_yorumla.py. Döngü 2: SHAP permütasyon → analitik doğrusal SHAP (5,5 dk → 12 sn), açıklama kuralı ve yanlılık notu · Kapılar: make yorumla ✅ · make test 55 passed · test-veri 13 passed · lint ✅ · K10 ✅ · makullük 4/4 ✅ · Sonraki: Faz 6.

## 2026-10-04 — Faz 6, döngü 1
Yapılan: tahmin.py (final yeniden eğitim, quantile aralık, doğrulamada kalibrasyon), app/streamlit_app.py (AppTest ile hatasız), README.md, test_tahmin.py, test_rapor.py · Kapılar: temiz durumdan `make hepsi` exit 0 (60 sn, çıktılar bayt düzeyinde aynı) · make test-tam 86 passed · make test 57 passed · make test-veri 13 passed · lint ✅ · `python -c "import app.streamlit_app"` exit 0 · README başlıkları ✅ · alt≤tahmin≤üst %99,8 ✅ · K9 ✅ (git status temiz, push yok) · PROJE TAMAMLANDI.

## 2026-11-22 — Üçlük devrimi, Görev 6 (notebook)
Yapılan: notebooks/ucluk_devrimi.ipynb (8 bölüm, yalnızca src/ çağrıları + grafik), tests/test_notebook.py (rapor), reports/ çıktıları (lig_sezon, hacim, donem_liderleri, tipler, verim_metrikler, karsi_olgusal, bulgular, 10 PNG, test_kullanildi.flag) · Kapılar: ./make notebook exit 0 (~45-60 sn) · pytest -m rapor tests/test_notebook.py 1 passed · make test 43 passed · lint ✅ · hata çıktısı 0.
Makullük: PAR3 0,170 (2000) → 0,415 (2025) ✅ beklenen aralıkta · dönem liderleri Curry/Harden/Lillard/Mitchell ✅ · "üçlük atan uzun" kümesi YOK (k=4; 3-and-D %20→%52, Klasik uzun %15→%9) — dürüstçe raporlandı · LightGBM doğrulamada Ridge ve ortalamayı yeniyor (TS MAE .0353/.0388/.0536; 2P% .0476/.0525/.0731) ✅ · testte LightGBM ≈ Ridge (MAE biraz kötü, RMSE/R² iyi) — notebook'ta açıkça yazıldı · alarm yok (R² ≤ 0,35) · ek bulgu: 2021-22, 2022-23, 2024-25, 2025-26'da 2'liğin şut başı getirisi üçlüğe eşit/üstün.

## 2026-11-28 — Üçlük devrimi, Görev 7 (site)
Yapılan: src/web_sitesi.py + site/sablon.html → site/index.html (9 bölüm, JSON → SVG grafikler, koyu tema), anlati_kontrol, tests/test_web_sitesi.py · Kapılar: ./make site exit 0 · testler ✅ · lint ✅ · tarayıcıda 11 grafik, 375 px'te yatay kaydırma yok, konsol hatası yok · bir düzeltme turu (nedensellik dili ve test metriği ifadeleri).

## 2026-11-28 — Üçlük devrimi, Görev 8 (belgeler ve son doğrulama)
Yapılan: CLAUDE.md, İskelet.md, .claude/agents/Agent.md, README.md yeni projeye göre baştan yazıldı; KARARLAR.md K-026…K-034; logs/DURUM.md ve FINAL_RAPOR.md yenilendi; Makefile ve src/__init__.py başlık satırları güncellendi · Kapılar: temiz durumdan (reports/, site/index.html, data/processed/ silinmiş; data/raw dokunulmadı) ./make hepsi exit 0 (56 sn) · reports/ ve site/index.html bayt düzeyinde aynı, notebook'ta yalnızca zaman damgaları · ./make test-tam 71 passed · ./make test 52 · ./make test-veri 17 · ./make lint ✅ · yerel yol taraması temiz · PROJE TAMAMLANDI.

## 2026-11-28 — Ek: şut haritası (K-036)
Yapılan: `LeagueDashTeamShotLocations` ile 26 sezonun takım × bölge şut toplamları önbelleğe alındı; `src/saha.py` (sezon/dönem bölge tabloları, saha geometrisi); notebook bölüm 3.1 (dönem small multiples, şut başına sayı haritası, bölge payları); site 03 · Saha bölümü (ölçü, dönem, tek sezon seçimi; `saha_anlati_kontrol`). · Kapılar: `make veri`, `make notebook`, `make site` exit 0; `make test-tam` 85 passed; `make lint` temiz; tarayıcıda masaüstü ve 375 px kontrol, konsol hatası yok; yerel yol taraması temiz. Model sonuçları ve test bayrağı değişmedi. · Sonraki: kullanıcı push + Vercel.

## 2026-12-01 — Ek: oyuncu şut haritaları (K-037)
Yapılan: Toplam üçlük denemesine göre ilk 12 oyuncunun 209 oyuncu-sezon şut kaydı (`ShotChartDetail`) önbelleğe alındı; `src/saha.py` oyuncu fonksiyonları; notebook bölüm 4.1 (12 oyuncu nokta haritası, ilk/son dönem orta mesafe kıyası); sitede Oyuncular bölümünde oyuncu seçicili nokta haritası ve oyuncu/lig bölge tablosu. · Kapılar: `make notebook`, `make site` exit 0; `make test-tam` 92 passed; `make lint` temiz; tarayıcıda masaüstü (koyu tema) ve 375 px kontrol, konsol hatası yok; yerel yol taraması temiz. Model sonuçları ve test bayrağı değişmedi. · Sonraki: kullanıcı push + Vercel.

## 2026-12-01 — Ek: site hareket ve görsel iyileştirme (K-038)
Yapılan: Tailwind tarzı hareket dili düz CSS + küçük betikle: açılış animasyonları ve sayaçlar, kaydırınca belirme, çizgi çizme, çubuk büyütme, ısı haritası renk geçişi, oyuncu noktaları, etkin bölüm göstergesi, ilerleme çubuğu, hover/active durumları; azaltılmış hareket desteği. · Kapılar: `make site` exit 0; `make test-tam` 92 passed; `make lint` temiz; tarayıcıda masaüstü ve 375 px kontrol, konsol hatası yok. · Sonraki: kullanıcı push + Vercel.

## 2026-12-01 — Ek: 30 oyuncu, modern tasarım, yaygın animasyon (K-039)
Yapılan: Harita oyuncuları 12 → 30 (499 oyuncu-sezon, 481.788 şut; indirme bir kez DNS hatasıyla kesildi, önbellekle tamamlandı); oyuncu noktaları `site/oyuncular/<id>.json` dosyalarına taşındı (sayfa ~157 KB); site yeniden tasarlandı (cam kartlar, yüzen hap menü, Unbounded / Manrope / JetBrains Mono, "göç eden şutlar" açılış sahası); animasyonlar tüm bölümlere yayıldı; `oyuncu_sut.csv` git dışında. · Kapılar: `make veri`, `make notebook`, `make site` exit 0; `make test-tam` 93 passed; `make lint` temiz; tarayıcıda masaüstü ve 375 px, konsol hatası yok; model çıktıları değişmedi. · Sonraki: kullanıcı push + Vercel.

## 2026-12-01 — Sınırların ele alınması (K-040 – K-044)
Yapılan: resmi takım toplamları ve tempo; 1979-80'den lig tarihçesi; kısa çizgi doğal deneyi (takım düzeyi, işaret testi, plasebo); 5 ft mesafe dilimleri, tüm oyuncuların bölge toplamları, 2P% ayrıştırması; oyuncu fotoğrafları; noktaların betikle yüklenmesi (file:// düzeltmesi). Notebook'a 3.1-3.5 ve 4.2 bölümleri, siteye Tarih ve Deney bölümleri eklendi; sınırlar metni yeniden yazıldı. · Kapılar: `make test-tam` 121 passed, `make lint` temiz, model çıktıları ve test bayrağı değişmedi. · Sonraki: kullanıcı incelemesi.

## 2026-12-01 — 2000 öncesi sezonlar ve açılış sezon şeridi (K-045, K-046)
Yapılan: karşı-olgusal 20 oyuncu (fotoğraflı); aramalı oyuncu seçici; 1996-97 → 1999-00 oyuncu-sezonları (`birlesik_erken.csv`) ve 1997-98 → 1999-00 oyuncu bölgeleri ile şutları; erken sezonlar kümelemeye katılmadan `tiplere_ata` ile mevcut tiplere; hacim, tip payı, orta mesafe sayımı, dönem liderleri, ısı haritası, oyuncu şut haritaları ve "Bir şut kaç sayı getirir?" grafiği 2000 öncesine uzandı; mesafe dilimleri 1996-97'den; açılışta sezon şeridi ve kendiliğinden oynayan kararlı göç; Tarih bölümünde verilerden üretilen zaman çizelgesi; sezon × mesafe yoğunluk haritası; bölüm başlarında gösterge satırları. Metindeki karşılaştırmalar 2000-01'den kaldı. · Kapılar: `make notebook`, `make site` exit 0; `make test-tam` 126 passed; `make lint` temiz; model çıktıları, test bayrağı ve `tipler.json` değişmedi. · Sonraki: kullanıcı push + Vercel.

## 2026-12-01 — Duyarlı görünüm ve NBA günlüğü (K-047)
Yapılan: 375 / 768 px ölçümüne göre tablolar karta dönüşüyor, tablet kırılımları, 2P% ayrıştırma etiketleri, sezon şeridinde kaydırarak seçim; `src/blog.py` + `site/blog_sablon.html` ile `blog/yazilar/*.md` → `site/blog/`; ana sayfada "Günlük" bağlantısı; `tests/test_blog.py`. · Kapılar: `make site` exit 0; `make test-tam` 137 passed; `make lint` temiz; telefon, tablet ve masaüstünde yatay taşma ve konsol hatası yok. · Sonraki: kullanıcı ilk yazıyı ekler, push + Vercel.
