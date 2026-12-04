# İskelet.md — Proje İskeleti ve Sınırları

> Bu dosya projenin **yapısını** (ne nerede durur, hangi fonksiyon neyi döndürür) ve
> **sınırlarını** (ne yapılır, ne asla yapılmaz) tanımlar. CLAUDE.md "ne ve neden",
> Agent.md "nasıl çalışılır" sorusunu cevaplar; bu dosya "hangi çerçevede" sorusunu cevaplar.
> Bu dosyadaki bir kuralı değiştirmek **kapsam değişikliğidir**: ajan bunu yapmaz.

---

## 1. Klasör Yapısı

```
Nba_PPG_Tahmin/                # depo adı eski projeden; yeniden adlandırma kullanıcıda
├── CLAUDE.md                  # Proje rehberi (otomatik okunur)
├── İskelet.md                 # Bu dosya
├── .claude/
│   ├── agents/Agent.md        # Otonom ajan tanımı
│   └── settings.json          # İzin verilen komutlar
├── KARARLAR.md                # Her karar + gerekçe (yalnızca eklenir)
├── README.md                  # Şablon §6
├── requirements.txt           # Sürüm sabitli (K-004)
├── Makefile                   # Tek doğruluk kaynağı olan komutlar (TAB girintili)
├── make, make.bat, mini_make.py  # GNU make yoksa aynı Makefile'ı çalıştıran sarmalayıcılar (K-002)
├── config.yaml                # Tüm sabitler (§5)
├── pytest.ini                 # Test işaretleri: veri, rapor (§9)
├── ruff.toml
├── .gitignore                 # .venv/, __pycache__/, önbellekler, .superpowers/
├── data/
│   ├── raw/                   # API önbelleği: {olcum}_{yil}.csv — ASLA silinmez
│   └── processed/             # birlesik_ham, bolge_ham, takim_ham, takim_gelismis, mesafe_ham,
│                              # oyuncu_bolge_ham, bolge_erken_ham, birlesik_erken,
│                              # oyuncu_bolge_erken_ham, oyuncu_sut (make veri)
├── src/
│   ├── __init__.py
│   ├── ayarlar.py             # config.yaml okuyucu, yollar, loglama
│   ├── veri_topla.py          # nba_api + önbellek + takas birleştirme
│   ├── lig.py                 # Lig tablosu (resmi takım toplamları), tarihçe, karşılaştırmalar
│   ├── dogal_deney.py         # Kısa üçlük çizgisi doğal deneyi (K-042)
│   ├── oyuncu.py              # Oyuncu öznitelikleri, hacim eşikleri, dönem liderleri
│   ├── saha.py                # Şut bölgeleri, mesafe dilimleri, 2P% ayrıştırması, oyuncu bölgeleri
│   ├── tipler.py              # KMeans oyuncu tipleri, sezon payları, erken sezonların atanması
│   ├── verim_model.py         # Bölme, baseline'lar, LightGBM, test koruması, SHAP, karşı-olgusal
│   ├── web_sitesi.py          # reports/ → site/index.html, anlati_kontrol
│   └── blog.py                # blog/yazilar/*.md → site/blog/ (NBA günlüğü, K-047)
├── notebooks/
│   └── ucluk_devrimi.ipynb    # Hikâye + ML; make notebook ile yerinde, çıktılarıyla çalışır
├── tests/
│   ├── conftest.py            # Sentetik veri (ağ gerektirmez)
│   └── test_*.py              # Katalog §9
├── reports/
│   ├── figures/*.png          # Notebook grafikleri (README ve notebook için)
│   ├── lig_sezon.csv, hacim.csv, donem_liderleri.csv, bolge_sezon.csv, bolge_donem.csv
│   ├── hacim_tarihce.csv, tip_paylari_tarihce.csv, orta_mesafe_tarihce.csv (2000 öncesi dahil)
│   ├── harita_oyunculari.csv, oyuncu_bolge.csv, oyuncu_sut_ornek.csv
│   ├── tipler.json, verim_metrikler.json, karsi_olgusal.json, bulgular.json
│   └── test_kullanildi.flag   # Test seti koruması (§7.5)
├── site/
│   ├── sablon.html            # Yer tutuculu şablon (elle düzenlenir)
│   ├── blog_sablon.html       # Günlük sayfalarının şablonu (elle düzenlenir)
│   ├── blog/                  # Üretilir (make site / make blog): index.html + <kısa-ad>.html
│   ├── index.html             # Üretilir (make site), commit edilir; Vercel bunu sunar
│   └── vercel.json            # Tek Vercel projesi, kök dizin site/: derleme betiği + /altust adresleri (K-057)
├── blog/yazilar/             # Kullanıcının günlük notları (Markdown + YAML ön bilgi); taslaklar yayınlanmaz
├── docs/
│   ├── TASARIM.md             # Üç sitenin ortak tasarım dili (K-052)
│   └── superpowers/           # Tasarım spec'i ve uygulama planı (tarihsel kayıt, değiştirilmez)
├── projeler/                  # Ayrı NBA projeleri, geçmişleriyle taşındı (K-051); kendi kuralları,
│   │                          # testleri ve Vercel projeleri var; bu projenin make hedefleri dokunmaz
│   ├── fantezi/               # Fantezi 9-cat değerleri (Python → statik output/site/) → /fantezi
│   └── altust/                # Sezon öncesi Alt/Üst tahmin oyunu (HTML + TypeScript, Vite; /altust)
└── logs/
    ├── DURUM.md               # Anlık durum
    ├── ilerleme.md            # Kronolojik günlük (yalnızca eklenir)
    └── FINAL_RAPOR.md
```

---

## 2. Modül Arayüzleri

Fonksiyon adları ve imzaları sabittir; modüller ve notebook bunlara dayanır. Tüm fonksiyonlar
girdi DataFrame'ini değiştirmez.

| Modül | Fonksiyon | Girdi → Çıktı |
|---|---|---|
| `ayarlar` | `ayarlari_yukle(yol="config.yaml") -> dict` | YAML → sözlük |
| `ayarlar` | `yol_al(anahtar, ayar=None) -> Path` · `loglama_kur() -> None` | `yollar` anahtarı → mutlak yol |
| `veri_topla` | `sezon_cek(yil, olcum) -> pd.DataFrame` | Önbellek varsa oradan, yoksa API (backoff'lu) |
| `veri_topla` | `tum_sezonlari_topla(bas, bit) -> pd.DataFrame` | Base + Advanced, takaslar GP ağırlıklı birleşik |
| `veri_topla` | `ham_birlesik_yolu() -> Path` | `data/processed/birlesik_ham.csv` |
| `veri_topla` | `bolge_cek(yil) -> pd.DataFrame` · `tum_bolgeleri_topla(bas, bit)` · `bolge_ham_yolu()` | Takım × bölge şut toplamları (`TEAM_ID, BOLGE, FGM, FGA`), `data/raw/Bolge_{yil}.csv` önbellekli; `data/processed/bolge_ham.csv` |
| `saha` | `bolge_sezon_tablosu(ham) -> pd.DataFrame` | `SEZON_YIL, BOLGE, FGM, FGA, FGA_PAYI, FG_PCT, SUT_BASI` (5 bölge, köşeler birleşik, geri saha hariç) |
| `saha` | `bolge_donem_tablosu(sezon, donem_uzunluk) -> pd.DataFrame` | Aynı sütunlar `DONEM` ile; oranlar dönem toplamlarından |
| `saha` | `bolge_bul(x, y) -> np.ndarray` · `kose_yuksekligi()` · `SAHA` | Saha koordinatı (feet) → bölge kodu; çizim geometrisi |
| `veri_topla` | `sut_cek(oyuncu_id, yil)` · `tum_sutlari_topla(df, n, ek=None)` · `oyuncu_sut_yolu()` | Oyuncu-sezon şut koordinatları, `data/raw/sut/{id}_{yil}.csv` önbellekli; oyuncular yalnızca `df`'den seçilir, `ek` (2000 öncesi oyuncu-sezonlar) o oyuncuların erken sezonlarını ekler; `data/processed/oyuncu_sut.csv` |
| `saha` | `harita_oyunculari(df, n) -> pd.DataFrame` | Σ FG3A × GP'ye göre ilk n oyuncu (`PLAYER_ID, PLAYER_NAME, FG3A_TOPLAM, ILK_YIL, SON_YIL`) |
| `saha` | `sut_hazirla(sut, donem_uzunluk, ilk, son)` · `oyuncu_bolge_tablosu(sut)` · `sut_ornekle(sut, n, random_state)` · `karsilastirma_donemleri(oyuncu_bolge, oyuncu_id, min_sut)` | Koordinat (feet), bölge, dönem; oyuncu × dönem × bölge tablosu ("Tümü" dahil); oyuncu-dönem başına örnek; ≥ min_sut şutlu ilk/son dönem |
| `lig` | `lig_sezon_tablosu(df, fta_katsayi=0.44) -> pd.DataFrame` | Sezon başına bir satır (sütunlar aşağıda) |
| `lig` | `lig_sezon_yolu() -> Path` | `reports/lig_sezon.csv` |
| `oyuncu` | `filtrele(df, min_gp, min_dakika) -> pd.DataFrame` | GP ≥ min_gp ve MIN ≥ min_dakika |
| `oyuncu` | `oyuncu_oznitelikleri(df) -> pd.DataFrame` | + `PAR3, FTR, FG2_PCT, BLK_36` (payda 0 → NaN) |
| `oyuncu` | `hacim_esikleri(df, esikler) -> pd.DataFrame` | `SEZON_YIL, ESIK_3, ESIK_5, ESIK_8` |
| `oyuncu` | `donem_liderleri(df, donem_uzunluk, n) -> pd.DataFrame` | `DONEM, PLAYER_NAME, FG3A, FG3_PCT, SIRA` |
| `tipler` | `TIP_OZNITELIKLERI` | `PAR3, FTR, AST_PCT, REB_PCT, BLK_36, USG_PCT` |
| `tipler` | `k_sec(X, k_araligi, random_state) -> (int, dict[int, float])` | Silüet skoruyla k |
| `tipler` | `tipleri_bul(df, k_araligi, random_state) -> (df, profil)` | `TIP`, `TIP_ADI` + profil tablosu (`profil.attrs`: ölçekleyici ve KMeans) |
| `tipler` | `tiplere_ata(df, profil) -> pd.DataFrame` | Kümelemeye katılmayan satırlar (2000 öncesi) aynı ölçek ve merkezlerle mevcut tiplere: `TIP`, `TIP_ADI` |
| `tipler` | `tip_adi_ver(profil) -> dict[int, str]` | Kural tabanlı, deterministik adlar |
| `tipler` | `tip_paylari(df) -> pd.DataFrame` · `tipler_kaydet(profil, paylar, skorlar, yol)` | Sezon × tip payı → `reports/tipler.json` |
| `verim_model` | `zamansal_bol(df, bolme) -> (egitim, dogrulama, test)` | Yıl bazlı, ayrık |
| `verim_model` | `model_verisi(df, hedef, oznitelikler) -> (X, y)` | Hedefi NaN satırlar atılır |
| `verim_model` | `baseline_tahminleri(egitim, degerlendirme, hedef, oznitelikler, alphalar, random_state) -> dict` | `sezon_ortalamasi` (eğitim ortalaması), `ridge` |
| `verim_model` | `lgbm_ayarla(egitim, dogrulama, hedef, oznitelikler, izgara, random_state) -> (model, parametreler)` | Izgara + erken durdurma, doğrulama MAE'si |
| `verim_model` | `metrikler(y, tahmin) -> dict` | `MAE, RMSE, R2` |
| `verim_model` | `test_degerlendir(model, parametreler, test, hedef, oznitelikler, bayrak_yolu) -> dict` | Bayrakla korumalı tek test (§7.5) |
| `verim_model` | `tum_veride_egit(df, hedef, oznitelikler, parametreler, random_state)` | 2000-2025 tamamında, `n_estimators = best_iteration` |
| `verim_model` | `shap_onemleri(model, X, n=2000, random_state=42)` · `kismi_bagimlilik(model, X, sutun, izgara)` | `OZNITELIK, ORT_ABS_SHAP` · `DEGER, ORT_TAHMIN` |
| `verim_model` | `karsi_olgusal(model, satirlar, oznitelikler, artis)` · `karsi_olgusal_satirlari(df, oznitelikler, yil, oyuncular=None)` | PAR3 + artış, [0, 1]'e kırpılır |
| `verim_model` | `verim_calistir(df, ayar, oyuncular=None, rapor_dizini=None) -> dict` | Tüm zincir → `verim_metrikler.json`, `karsi_olgusal.json` |
| `web_sitesi` | `site_verisi(lig, hacim, liderler, tipler, metrik, karsi) -> dict` | Sayfaya gömülen JSON |
| `web_sitesi` | `anlati_kontrol(veri, bulgular) -> None` | Sabit metin iddiası tutmuyorsa `ValueError` |
| `web_sitesi` | `sablonu_doldur(html, degerler) -> str` · `site_olustur() -> Path` | Eksik/artık yer tutucu → `ValueError` |
| `blog` | `yazi_oku(yol, ayar)` · `yazilari_topla(dizin, ayar, taslaklar=False)` | Ön bilgi doğrulanır (baslik, tarih zorunlu); en yeni önce; taslaklar ve `_` ile başlayanlar varsayılan olarak alınmaz |
| `blog` | `blog_olustur(yazi_dizini, cikti_dizini, ayar, taslaklar=False) -> list[Path]` | `index.html` + yazı sayfaları; eski `.html` sayfaları silinir |

`lig_sezon_tablosu` sütunları: toplamlar `FGA, FGM, FG3A, FG3M, FTA, FTM, OREB, TOV, PTS`;
türetilmiş `FG2A, FG2M, FG2_PCT, FG3_PCT, PAR3 (= FG3A/FGA), HUCUM (= FGA − OREB + TOV +
0,44·FTA), FG3A_100, PTS_100, TS_PCT, SUT_BASI_2 (= 2·FG2_PCT), SUT_BASI_3 (= 3·FG3_PCT),
SUT_BASI`.

`veri_topla`, `lig` ve `web_sitesi` `python -m src.<modul>` ile çalıştırılabilir.

---

## 3. Veri Sözleşmesi (`data/processed/birlesik_ham.csv`)

- **Benzersiz anahtar:** (`PLAYER_ID`, `SEZON_YIL`) — tekrar eden satır yok.
- **Sütunlar:** `PLAYER_ID, PLAYER_NAME, TEAM_ID, SEZON_YIL, TEAM_ABBREVIATION, AGE, GP, MIN,
  FGM, FGA, FG3M, FG3A, FTM, FTA, OREB, DREB, REB, AST, TOV, STL, BLK, PF, PTS, PLUS_MINUS,
  USG_PCT, TS_PCT, EFG_PCT, AST_PCT, REB_PCT, PIE, PACE, OFF_RATING, DEF_RATING`.
- **Zorunlu ve kontrol edilen:** `PLAYER_ID, PLAYER_NAME, TEAM_ABBREVIATION, SEZON_YIL, AGE, GP,
  MIN, PTS, FGM, FGA, FG3M, FG3A, FTM, FTA, AST, REB, TOV, USG_PCT, TS_PCT`.
- **Değer aralıkları:** `AGE` 18-45 · `GP` 1-85 · `MIN` 0-48 · `PTS` ≥ 0 ve < 40 (PerGame
  ölçeği) · `USG_PCT` 0-1 · `TS_PCT` 0-1,5.
- **Kapsam:** 2000-2025 aralığındaki 26 yılın her biri ≥ 350 satır; toplam 10.000-15.000 satır.
- **Takaslar:** GP ağırlıklı birleştirilir, `TEAM_ABBREVIATION` = son takım.
- `PACE`, `OFF_RATING`, `DEF_RATING`, `PIE` tabloda durur ama analizde kullanılmaz (K-027).
- `data/raw/kadro_2026-27_*.csv` eski projeden kalan kadro görüntüsüdür; kullanılmaz,
  silinmez (`data/raw/` dokunulmazdır).

---

## 4. Analiz Tanımları

| Grup | Tanım |
|---|---|
| Filtre (oyuncu analizleri, model, tipler) | `GP ≥ 20`, `MIN ≥ 10`. Lig toplamlarında filtre yok. |
| Oyuncu oranları | `PAR3 = FG3A/FGA`, `FTR = FTA/FGA`, `FG2_PCT = (FGM−FG3M)/(FGA−FG3A)`, `BLK_36 = 36·BLK/MIN`; payda 0 → NaN |
| Dönemler | 5 yıllık dilimler (2000-2004 …); 2025 tek başına son dilim |
| Tipler | Standartlaştırılmış `TIP_OZNITELIKLERI`, `KMeans(n_init=10, random_state=42)`, k ∈ [4, 8] silüetle; tüm sezonlar birlikte |
| Model hedefleri | `TS_PCT`, `FG2_PCT` |
| Model öznitelikleri | `PAR3, FTR, USG_PCT, AST_PCT, REB_PCT, AGE, MIN, SEZON_YIL`; yasak: `EFG_PCT, PTS, FGM, FG3M, FG_PCT` |
| Bölme | Eğitim ≤ 2019 · doğrulama 2020-2022 · test 2023-2025 |
| Karşı-olgusal | 2025 sezonu, seçilmiş oyuncular + "Ortalama oyuncu" (2025 medyanları); `PAR3 + 0,10`, [0, 1]'e kırpılır |
| `bulgular.json` | `par3_ilk/son`, `fg3a100_ilk/son`, `ilk_yil`, `son_yil`, `esik_ust_yil` (lig `SUT_BASI_3 > SUT_BASI_2` olan ilk sezon), `iki_esit_ustun_yillar` (`SUT_BASI_2 ≥ SUT_BASI_3` olan sezonlar), `satir`, `oyuncu_sezon_filtreli` |

---

## 5. Yapılandırma

**config.yaml** (gerçek dosya)
```yaml
veri:
  baslangic_yil: 2000
  bitis_yil: 2025
  bekleme_sn: 1.0
  max_deneme: 5          # üstel geri çekilme: 2, 4, 8, 16, 32 sn
  timeout_sn: 60
filtre: {min_gp: 20, min_dakika: 10}
bolme: {egitim_son_yil: 2019, dogrulama_yillari: [2020, 2022], test_yillari: [2023, 2025]}
lig: {hucum_fta_katsayi: 0.44}
oyuncu: {hacim_esikleri: [3, 5, 8], donem_uzunluk: 5, donem_lider_sayisi: 5}
tipler: {k_araligi: [4, 8]}
verim:
  hedefler: [TS_PCT, FG2_PCT]
  oznitelikler: [PAR3, FTR, USG_PCT, AST_PCT, REB_PCT, AGE, MIN, SEZON_YIL]
  ridge_alpha: [0.1, 1, 10, 100]
  lgbm: {num_leaves: [15, 31, 63], learning_rate: [0.03, 0.1], n_estimators: 3000, early_stopping: 100}
  karsi_olgusal_artis: 0.10
site: {notebook_url: "https://github.com/MuratEfeCamoglu/Nba_PPG_Tahmin/blob/master/notebooks/ucluk_devrimi.ipynb"}
model:
  random_state: 42
yollar: {ham: data/raw, islenmis: data/processed, modeller: models, raporlar: reports, sekiller: reports/figures}
kisa_sezonlar: [2011, 2019, 2020]
```
`yollar.modeller` ve `kisa_sezonlar` eski projeden kalmıştır, kodda okunmaz. `site.notebook_url`
depo adı değişirse güncellenir.

**requirements.txt:** `pandas, numpy, scikit-learn, lightgbm, shap, matplotlib, seaborn, nba_api,
pyyaml, joblib, pytest, ruff, jupyter, nbformat, ipykernel` (sürüm sabitli).

**Makefile hedefleri:** `kur, veri, notebook, site, test, test-veri, test-tam, lint, hepsi`.
`hepsi` = `veri notebook site`. `notebook` = `$(PY) -m nbconvert --to notebook --execute
--inplace notebooks/ucluk_devrimi.ipynb` (K-025).

**.claude/settings.json** — otonom çalışma için izin verilen komutlar (`make`, `python`, `pytest`,
`ruff`, `git add/commit/status/diff/log/push`, `Edit`, `Write`); zorla push, `sudo`, `rm -rf` yasak
(K-060).

---

## 6. README Şablonu

Başlıklar bu sırayla bulunur:

1. Başlık + tek paragraf hikâye
2. `## Ana bulgular` — her grup için kaynak dosya (`reports/...`) yazılır; sayılar dosyayla aynı
3. `## Yöntem` — veri, lig toplamı ve hücum, oyuncu analizleri, tipler, model ve bölme
4. `## Notebook` — `notebooks/ucluk_devrimi.ipynb` bağlantısı
5. `## Web sitesi` — Vercel adresi (kullanıcı doldurur), `anlati_kontrol` notu
6. `## Nasıl çalıştırılır` — `make kur`, `make hepsi`, Windows notu
7. `## Sınırlar`
8. `## Klasör yapısı`

---

## 7. Proje Sınırları

### 7.1 Kapsam İçi
Normal sezon, maç başı istatistikler, 2000-01 → 2025-26; lig geneli trendler ve şut
matematiği; lig geneli şut bölgesi ısı haritası (5 bölge, dönem/sezon); oyuncu hacmi ve dönem liderleri; KMeans oyuncu tipleri; TS% ve 2P% için açıklayıcı
LightGBM (Ridge ve eğitim ortalaması kıyas), SHAP, kısmi bağımlılık, küçük karşı-olgusal;
notebook; statik tek sayfa site.

### 7.2 Kapsam Dışı (yapılmaz, önerilmez bile — yalnızca "Sınırlar"da anılabilir)
Gelecek sezon tahmini (PPG ya da üçlük) · tek tek şut koordinatları ve oyuncu bazında şut
haritaları (lig geneli bölge haritası K-036 ve üçlüğü en çok kullanan 30 oyuncunun nokta
haritası K-037 kapsam içi) · play-by-play · oyuncu
takip verisi · 2000 öncesi sezonlar · playoff · derin öğrenme · nedensel çıkarım yöntemleri
iddiası · canlı veri · başka ligler · siteyi ajan eliyle yayınlamak.

### 7.3 Veri Kaynağı Sınırları
- Tek kaynak: `nba_api`. Başka site kazınmaz (Basketball-Reference dahil).
- Önbellekte dosya varsa API'ye gidilmez. `data/raw/` hiçbir koşulda silinmez.
- İstekler arası en az `bekleme_sn`, en fazla `max_deneme` deneme, üstel geri çekilme.

### 7.4 Teknik Sınırlar
- Python 3.11 uyumlu kod, yalnızca CPU.
- `requirements.txt` dışına paket eklemek ancak zorunluysa ve `KARARLAR.md`'ye gerekçeyle.
- `make hepsi` 30 dakikadan kısa sürmeli (ölçülen: ~1 dk).
- Site derleme ve ağ erişimi gerektirmez; dış betik yüklemez (yalnızca Google Fonts yazı
  tipleri; yüklenemezse sistem yazı tipine düşer).

### 7.5 Metodolojik Sınırlar (ihlali = proje geçersiz)
- Rastgele train/test bölmesi yasak; yalnızca §5'teki yıl bazlı bölme.
- Hiperparametre seçimi ve erken durdurma yalnızca doğrulama setiyle.
- Test seti yalnızca `verim_model.test_degerlendir` ile kullanılır. İlk kullanımda
  `reports/test_kullanildi.flag` dosyasına her hedef için seçilen LightGBM parametreleri yazılır;
  bayrak varken **farklı** parametreyle test değerlendirmesi `RuntimeError` ile reddedilir; aynı
  ayarla yeniden üretim serbesttir.
- Test sonuçlarına bakıp modele, özniteliklere veya hiperparametrelere geri dönülmez.
- `config.yaml`'daki filtre, bölme ve öznitelik listeleri değiştirilmez.
- Model sonuçları "etki", "neden olur" diliyle sunulmaz; "ilişkili", "modele göre" denir.
  Karşı-olgusal bölüm her yerde "ilişkisel, nedensel değil" uyarısı taşır.
- Sitede, README'de ve notebook metninde elle yazılmış sayı olmaz.

### 7.6 Dosya Sistemi ve Güvenlik Sınırları
- Yalnızca proje klasörü içinde çalışılır; geçici betikler oturumun scratchpad dizininde (K-019).
- `sudo`, `rm -rf`, zorla push (`--force`, `-f`), `master`'a doğrudan push, global paket kurulumu
  yasak. Çalışma dalına `git push` serbest (K-060).
- Ağ erişimi yalnızca PyPI ve NBA istatistik API'si için.
- Gizli anahtar, token, kişisel bilgi veya yerel mutlak yol commit edilen dosyalara yazılmaz
  (notebook çıktıları dahil).

### 7.7 Otonomi Sınırları
İterasyon ve deneme limitleri Agent.md §5'te. Limitler aşıldığında ajan durur ya da
belgelenmiş kısmi sonuçla ilerler; sonsuz döngüye girmez.

---

## 8. Varsayılan Kararlar (Soru Sormak Yerine)

| Durum | Varsayılan karar |
|---|---|
| Aynı oyuncu-sezon için birden fazla satır | GP ağırlıklı ortalama ile birleştir, `TEAM_ABBREVIATION` = son takım |
| Advanced tabloda eşleşmeyen oyuncu | Base satırını tut, advanced sütunlar NaN |
| Öznitelikte NaN | LightGBM: NaN bırak · Ridge: eğitimde fit edilen medyanla doldur (sklearn Pipeline) |
| Payda 0 (FGA, FGA−FG3A, MIN) | NaN; inf asla |
| Hedef NaN | Satır o hedefin modelinden atılır |
| Hiperparametre arama | Yalnızca §5'teki ızgara; doğrulama MAE'si ile seç |
| LightGBM doğrulamada veya testte baseline'ı yenemiyor | Yorumlama modeli yine LightGBM (K-029); sonuç dürüstçe raporlanır |
| Silüet k aralığın sınırında | Kabul et, "kümeler betimsel" notuyla raporla (K-031) |
| Beklenen bir tip (ör. üçlük atan uzun) çıkmıyor | Adlandırma kuralını zorlama; yokluğu raporla |
| Site metni bir bulguya dayanıyor | `anlati_kontrol`'e koşul ekle; tutmazsa `make site` başarısız olsun |
| Grafik stili | Notebook: matplotlib `rcParams` ile özel tema (açık zemin `#fcfcfb`, yalnızca sol/alt eksen, açık gri ızgara, sabit sıralı kategorik renk listesi `SERI`), Türkçe etiketler · Site: JSON → SVG, açık/koyu tema |
| Belirsiz isimlendirme | Bu dosyadaki tabloya uy; yoksa Türkçe, küçük harf, alt çizgi |

---

## 9. Test Kataloğu

Birim testleri `conftest.py`'deki **sentetik** verilerle çalışır (ağ yok, hızlı). Gerçek veri
testleri `@pytest.mark.veri`, final çıktı testleri `@pytest.mark.rapor` ile işaretlenir. İşaretli
testler ilgili dosya yoksa **atlanmaz, başarısız olur**.

- `make test` → `pytest -m "not veri and not rapor"`
- `make test-veri` → `pytest -m veri` (`make veri` sonrası)
- `make test-tam` → `pytest` (`make hepsi` sonrası)

| Dosya | Doğruladığı şey |
|---|---|
| `test_duman.py` | Tüm `src` modülleri import ediliyor; config okunuyor; sentetik veri sözleşmeye uyuyor |
| `test_veri_topla.py` | Sezon dizgesi, önbellek varsa API çağrılmaz, geri çekilme, takas birleştirme |
| `test_veri.py` (veri) | Benzersiz anahtar, zorunlu sütunlar, değer aralıkları, 26 yıl, satır sayısı; lig makullük aralıkları; PAR3 2025 > 2000; bölge toplamları oyuncu toplamına %2 yakın, bölge isabet makullüğü; harita oyuncularının şut kaydı sayısı FGA × GP'ye %3 yakın (2000 öncesi sezonlar dahil, ilk sezon kısa çizgiden sonra); 2000 öncesi oyuncu-sezonlar aynı sözleşmeye uyar; takım sayıları genişleme tarihçesiyle aynı, denemeler yalnızca 1979-81'de eksik, oyuncu/takım toplamı ve formül/resmi hücum yakınlığı, tarihçe makullüğü, mesafe ve oyuncu bölge toplamlarının tutarlılığı |
| `test_lig.py` | Toplamlar = maç başı × GP, hücum ve oran formülleri, girdi değişmez, sıralı sezonlar; takım toplamları, eksik denemede kısmi toplam yok, tempo, oyuncu/takım ve formül/resmi hücum karşılaştırmaları |
| `test_dogal_deney.py` | Kısalma/uzama farkları, artan takım payları, yıllık değişim sıraları, kesin işaret testi, bölge üçlük kontrolü, özet |
| `test_saha.py` | Takımlar toplanır, köşeler birleşir, geri saha alınmaz, paylar 1'e toplanır, FGA 0 → NaN, dönemler toplamlardan, saha geometrisi; mesafe dilimleri, 2P% ayrıştırması tam, oyuncu bölge tablosu, orta mesafe sayımları; ana aralıktan önceki sezonlar tek erken dönem |
| `test_oyuncu.py` | PAR3/FTR/FG2_PCT, payda 0 → NaN, filtre eşikleri, hacim eşikleri, GP ağırlıklı dönem liderleri |
| `test_tipler.py` | Determinizm, k aralığı, belirgin kümeler bulunur, paylar toplamı 1, NaN satırlar atılır, adlandırma kuralları; eğitim satırları `tiplere_ata` ile aynı tipe düşer |
| `test_verim_model.py` | Bölme ayrık, hedef NaN atılır, Ridge NaN'la çalışır, LightGBM sentetik ilişkiyi öğrenir, bayrak farklı ayarı reddeder, karşı-olgusal kırpılır, kısmi bağımlılık, yasak öznitelik, alarm |
| `test_notebook.py` (rapor) | Rapor dosyaları dolu, notebook hatasız çalışmış, PAR3 artmış; 2000 öncesi tablolar doğru sezondan başlar, tip payları 1'e toplanır |
| `test_blog.py` | Ön bilgi, kısa ad, okuma süresi ve özet, Türkçe tarih, zorunlu alanlar, sıralama ve taslaklar, çakışan kısa ad, sayfa üretimi (kaçışlama, komşu bağlantıları, eski sayfa silme), boş günlük; (rapor) yayınlanan klasörde taslak yok |
| `test_web_sitesi.py` | Site verisi, biçimler, yer tutucu denetimi, `anlati_kontrol` ihlalleri, zaman çizelgesi durakları; (rapor) üretilen sayfa, grafiklerin 2000 öncesine uzanması |
