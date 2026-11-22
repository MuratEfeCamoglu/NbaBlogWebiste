# NBA Üçlük Devrimi — Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** PPG tahmin projesini, 2000 sonrası üçlük artışının verime, lige ve oyunun matematiğine etkisini lig geneli ve oyuncular üzerinden anlatan bir notebook + statik web sitesine dönüştürmek.

**Architecture:** Hesaplama `src/` altındaki test edilen saf modüllerde (`lig`, `oyuncu`, `tipler`, `verim_model`) yaşar. `notebooks/ucluk_devrimi.ipynb` bunları çağırıp hikâyeyi anlatır, grafikleri ve `reports/*.json|csv` çıktılarını yazar; `make notebook` onu yerinde çalıştırır. `src/web_sitesi.py` bu çıktılarla `site/sablon.html`'i doldurur; grafikler mevcut sitedeki gibi JSON'dan tarayıcıda SVG olarak çizilir.

**Tech Stack:** Python 3.11+, pandas, scikit-learn (KMeans, Ridge, silhouette), LightGBM, SHAP, matplotlib, Jupyter (nbconvert), pytest, ruff.

**Spec:** `docs/superpowers/specs/2026-11-22-ucluk-devrimi-design.md`

## Global Constraints

- Veri yalnızca `data/raw/` önbelleğinden; `data/raw/` silinmez; yeni API çağrısı gerekmez.
- Oyuncu analizleri filtresi: `GP ≥ 20`, `MIN ≥ 10` (config `filtre`). Lig toplamlarında filtre yok.
- Lig toplamı = Σ(maç başı değer × GP). Hücum: `HUCUM = FGA − OREB + TOV + 0,44 × FTA`.
- Zamansal bölme: eğitim ≤ 2019, doğrulama 2020-2022, test 2023-2025. Test bir kez, LightGBM ile.
- Yorumlama modeli LightGBM (sabit); Ridge ve sezon ortalaması baseline. Yorumlama için 2000-2025 tamamında aynı ayarlarla yeniden eğitim.
- Model hedefleri: `TS_PCT` ve `FG2_PCT`. `OFF_RATING` hedef olarak kullanılmaz.
- Karşı-olgusal: `PAR3 + 0,10`, [0, 1] aralığına kırpılır; "ilişkisel, nedensel değil" uyarısı.
- `random_state = 42`; tip ipuçları; Türkçe docstring; sütun/değişken adlarında Türkçe karakter yok; `print` yerine `logging`; sabitler `config.yaml`'dan.
- Sitedeki her sayı bir `reports/` dosyasından gelir. Notebook çıktılarıyla, `site/` içeriğiyle commit edilir. `git push` yok.
- Her görev sonunda yerel commit; mesaj sonuna `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Komutlar: Git Bash'te `./make <hedef>` (GNU make yoksa `mini_make.py`'ye düşer).

**Plan kararı (spec'ten küçük sapma):** Spec §6.3 grafiklerin `site/figures/`'a PNG olarak kopyalanmasını söylüyor. Mevcut site grafikleri JSON'dan SVG çizip karanlık temayı destekliyor; plan bu yolu seçer. PNG'ler yalnızca notebook ve README içindir.

## Review Focus

1. `FGA = 0` ya da `FGA − FG3A = 0` olan oyuncu-sezonları → oranlar NaN olmalı, sıfıra bölme hatası/inf olmamalı; model bu satırları hedef NaN ise atmalı. (Görev 3 testi)
2. Advanced eşleşmesi olmayan satırlar (`USG_PCT` vb. NaN) → LightGBM NaN'la çalışır; Ridge baseline eğitim setinde fit edilen medyanla doldurur. (Görev 5 testi)
3. Eski PPG `reports/test_kullanildi.flag` dosyası duruyorsa yeni test değerlendirmesi reddedilir → Görev 1 bu dosyayı siler; Görev 5 bayrağı yeni biçimle yazar ve farklı ayarda reddeder. (Görev 5 testi)
4. `PAR3` zaten ≥ 0,90 olan oyuncu → karşı-olgusal değer 1,0'a kırpılır, aralık dışına çıkılmaz. (Görev 5 testi)
5. Kısa sezonlar (2011, 2019, 2020) → maç sayısı payda olmadığı için oranlar normal ölçekte kalmalı. (Görev 2 gerçek veri testi: tüm sezonlarda aralık kontrolü)

---

### Task 1: PPG'yi kaldır, iskeleti yeniden kur

**Files:**
- Delete: `src/hedef.py`, `src/oznitelik.py`, `src/baseline.py`, `src/bolme.py`, `src/model.py`, `src/degerlendir.py`, `src/tahmin.py`, `src/kadro.py`, `src/pdf_rapor.py`, `src/yorumla.py`, `src/eda.py`, `app/` (tamamı), `indir.py`, `tests/test_hedef.py`, `tests/test_oznitelik.py`, `tests/test_baseline.py`, `tests/test_bolme.py`, `tests/test_model.py`, `tests/test_tahmin.py`, `tests/test_kadro.py`, `tests/test_rapor.py`, `tests/test_yorumla.py`, `tests/test_eda.py`, `tests/test_sizinti.py`, `tests/test_koruma.py`, `models/`, `reports/` içindeki tüm dosyalar (figures dahil), `data/processed/oyuncu_sezon.csv`, `data/processed/oznitelikler.csv`
- Modify: `config.yaml`, `requirements.txt`, `Makefile`, `.gitignore` (gerekirse), `tests/test_duman.py`, `tests/test_veri.py`, `tests/conftest.py`
- Keep: `src/veri_topla.py`, `src/ayarlar.py`, `src/web_sitesi.py` ve `site/` (Görev 6'da yeniden yazılır; bu görevde `make site` hedefi geçici olarak kaldırılabilir), `data/raw/` (dokunma), `mini_make.py`, `make`, `make.bat`

**Interfaces:**
- Produces: ana tablo `data/processed/birlesik_ham.csv` (`src.veri_topla.ham_birlesik_yolu()`), sütunlar mevcut haliyle (`PLAYER_ID, PLAYER_NAME, TEAM_ID, SEZON_YIL, TEAM_ABBREVIATION, AGE, GP, MIN, FGM, FGA, FG3M, FG3A, FTM, FTA, OREB, DREB, REB, AST, TOV, STL, BLK, PF, PTS, PLUS_MINUS, USG_PCT, TS_PCT, EFG_PCT, AST_PCT, REB_PCT, PIE, PACE, OFF_RATING, DEF_RATING`), `(PLAYER_ID, SEZON_YIL)` benzersiz.
- Produces: `conftest.sentetik_oyuncu_sezon(oyuncu_sayisi=300, tohum=42)` yukarıdaki sütunların hepsini (HEDEF_PTS olmadan) üretir; `FGM ≤ FGA`, `FG3M ≤ FG3A ≤ FGA`, `FTM ≤ FTA` tutarlı.
- Produces: `config.yaml` yeni bölümleri:

```yaml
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
```
  (`veri`, `model.random_state: 42`, `yollar`, `kisa_sezonlar` korunur; `marcel`, `aralik`, `sinirlar`, `kadro`, `bolme.tahmin_yil` ve `model` altındaki `ridge_alpha/rf/lgbm` silinir.)

- [ ] **Step 1:** Listelenen dosyaları `git rm` ile sil (`data/raw/` hariç).
- [ ] **Step 2:** `requirements.txt`: `streamlit` çıkar; `jupyter==1.1.1`, `nbformat==5.10.4`, `ipykernel==6.29.5` ekle (mevcut sürümler kurulamazsa en yakın uyumlu sürüm + KARARLAR.md).
- [ ] **Step 3:** `config.yaml`'ı yukarıdaki gibi güncelle.
- [ ] **Step 4:** `Makefile` hedefleri: `kur`, `veri` (yalnız `$(PY) -m src.veri_topla`), `notebook` (`$(PY) -m jupyter nbconvert --to notebook --execute --inplace notebooks/ucluk_devrimi.ipynb`), `site`, `test` (`-m "not veri and not rapor"`), `test-veri`, `test-tam`, `lint` (`ruff check src tests mini_make.py`), `hepsi: veri notebook site`. `.PHONY` buna göre.
- [ ] **Step 5:** `tests/conftest.py`: `HEDEF_PTS` üretimini kaldır, eksik sütunları (`FGM, FG3M, FTM, OREB, DREB, REB, TOV, STL, BLK, USG_PCT, TS_PCT, AST_PCT, REB_PCT, OFF_RATING`) tutarlı üret; yüzde `%5` satırda `USG_PCT` NaN olsun (Review Focus 2); birkaç satırda `FGA = 0` olsun (Review Focus 1).
- [ ] **Step 6:** `tests/test_duman.py` modül listesini `["src.ayarlar", "src.veri_topla", "src.lig", "src.oyuncu", "src.tipler", "src.verim_model", "src.web_sitesi"]` yap (yeni modüller henüz yoksa bu adımda yalnızca mevcut olanları listele, her görev kendi modülünü ekler). `tests/test_veri.py`: okuma yolu `ham_birlesik_yolu()`; `test_hedef_kurali` ve `HEDEF_PTS` referanslarını sil; satır sayısı aralığı 10.000-15.000 kalır (mevcut: 12.810).
- [ ] **Step 7:** Çalıştır: `./make test && ./make test-veri && ./make lint` → hepsi exit 0.
- [ ] **Step 8:** Commit: `git commit -m "temizlik: PPG pipeline'i kaldirildi, ucluk devrimi iskeleti"`

### Task 2: Lig geneli tablo ve şut matematiği (`src/lig.py`)

**Files:**
- Create: `src/lig.py`
- Test: `tests/test_lig.py`

**Interfaces:**
- Consumes: Görev 1 ana tablo şeması.
- Produces:
  - `lig_sezon_tablosu(df: pd.DataFrame, fta_katsayi: float = 0.44) -> pd.DataFrame` — sezon başına bir satır, `SEZON_YIL` artan. Sütunlar: toplamlar `FGA, FGM, FG3A, FG3M, FTA, FTM, OREB, TOV, PTS`; türetilmiş `FG2A, FG2M, FG2_PCT, FG3_PCT, PAR3 (=FG3A/FGA), HUCUM, FG3A_100 (=100·FG3A/HUCUM), PTS_100 (=100·PTS/HUCUM), TS_PCT (=PTS/(2·(FGA+0,44·FTA))), SUT_BASI_2 (=2·FG2_PCT), SUT_BASI_3 (=3·FG3_PCT), SUT_BASI (=(2·FG2M+3·FG3M)/FGA)`.
  - `lig_sezon_yolu() -> Path` → `reports/lig_sezon.csv`.

- [ ] **Step 1: Failing test** — elle hesaplanabilir iki oyunculu, iki sezonluk tablo:

```python
def test_toplamlar_mac_basi_carpi_gp():
    df = pd.DataFrame({"SEZON_YIL": [2000, 2000], "GP": [10, 20],
        "FGA": [10.0, 5.0], "FGM": [5.0, 2.0], "FG3A": [2.0, 1.0], "FG3M": [1.0, 0.0],
        "FTA": [4.0, 0.0], "FTM": [3.0, 0.0], "OREB": [1.0, 1.0], "TOV": [2.0, 1.0],
        "PTS": [14.0, 4.0]})
    t = lig_sezon_tablosu(df).iloc[0]
    assert t.FGA == 200 and t.FG3A == 40 and t.PTS == 220
    assert t.PAR3 == pytest.approx(0.2)
    assert t.HUCUM == pytest.approx(200 - 30 + 40 + 0.44 * 40)
    assert t.FG2_PCT == pytest.approx((90 - 10) / 160)
    assert t.SUT_BASI == pytest.approx((2 * 80 + 3 * 10) / 200)
    assert t.TS_PCT == pytest.approx(220 / (2 * (200 + 0.44 * 40)))
```
  Ayrıca `test_girdi_degismez` (girdi DataFrame kopyası eşit kalır) ve `test_sezonlar_sirali`.
- [ ] **Step 2:** `pytest tests/test_lig.py -v` → FAIL (modül yok).
- [ ] **Step 3:** `src/lig.py`'yi yaz (groupby + sum, sonra oranlar). Modülü `test_duman` listesine ekle.
- [ ] **Step 4:** `pytest tests/test_lig.py -v` → PASS.
- [ ] **Step 5: Gerçek veri testi** `tests/test_veri.py`'ye (`@pytest.mark.veri`): her sezon için `0.30 ≤ FG3_PCT ≤ 0.40`, `0.50 ≤ TS_PCT ≤ 0.60`, `0.9 ≤ SUT_BASI ≤ 1.2`, `95 ≤ PTS_100 ≤ 120`; ve `PAR3[2025] > PAR3[2000]`. Çalıştır `./make test-veri` → PASS. (Kalırsa önce kodu şüphelen; aralık dışı gerçek bir sezon varsa KARARLAR.md'ye yazıp yalnızca o sezonu gerekçeyle belgele — eşiği gevşetme.)
- [ ] **Step 6:** `./make lint` → 0 hata. Commit: `"lig: sezon tablosu ve sut matematigi"`.

### Task 3: Oyuncu düzeyi öznitelikler (`src/oyuncu.py`)

**Files:**
- Create: `src/oyuncu.py`
- Test: `tests/test_oyuncu.py`

**Interfaces:**
- Produces:
  - `filtrele(df: pd.DataFrame, min_gp: int, min_dakika: float) -> pd.DataFrame`
  - `oyuncu_oznitelikleri(df: pd.DataFrame) -> pd.DataFrame` — kopya + `PAR3 = FG3A/FGA`, `FTR = FTA/FGA`, `FG2_PCT = (FGM−FG3M)/(FGA−FG3A)`, `BLK_36 = 36·BLK/MIN`. Payda 0 → NaN (inf yok).
  - `hacim_esikleri(df: pd.DataFrame, esikler: list[float]) -> pd.DataFrame` — sütunlar `SEZON_YIL` + `ESIK_3`, `ESIK_5`, `ESIK_8` (FG3A ≥ eşik olan oyuncu sayısı).
  - `donem_liderleri(df: pd.DataFrame, donem_uzunluk: int, n: int) -> pd.DataFrame` — sütunlar `DONEM` (ör. `"2000-2004"`), `PLAYER_NAME`, `FG3A` (dönem içi GP ağırlıklı maç başı), `FG3_PCT` (dönem toplam FG3M/FG3A), `SIRA`; her dönem için FG3A'ya göre ilk `n`. Son dönem 2025'te biter (2025 tek başına kalırsa önceki döneme katılmaz, kendi dönemi olur — `"2025"`).

- [ ] **Step 1: Failing tests:** `test_par3_ftr_fg2`, `test_payda_sifir_nan` (`FGA=0` → `PAR3`, `FTR`, `FG2_PCT` NaN; `FGA=FG3A=4` → `FG2_PCT` NaN; hiçbir sütunda `np.isinf` yok), `test_filtre_esikleri` (GP=19 ya da MIN=9.9 elenir, 20/10 kalır), `test_hacim_esikleri` (FG3A [2.9, 3.0, 5.5, 8.0] → ESIK_3=3, ESIK_5=2, ESIK_8=1), `test_donem_liderleri_gp_agirlikli` (bir oyuncunun iki sezonu 10 GP×2.0 ve 30 GP×6.0 → 5.0).
- [ ] **Step 2:** `pytest tests/test_oyuncu.py -v` → FAIL.
- [ ] **Step 3:** `src/oyuncu.py`'yi yaz; payda için `np.where(payda > 0, pay / payda, np.nan)`. Duman listesine ekle.
- [ ] **Step 4:** `pytest tests/test_oyuncu.py -v` → PASS; `./make lint` → 0.
- [ ] **Step 5:** Commit: `"oyuncu: oznitelikler, hacim esikleri, donem liderleri"`.

### Task 4: Oyuncu tipleri (`src/tipler.py`)

**Files:**
- Create: `src/tipler.py`
- Test: `tests/test_tipler.py`

**Interfaces:**
- Consumes: `oyuncu_oznitelikleri`, `filtrele` (Görev 3).
- Produces:
  - `TIP_OZNITELIKLERI: list[str] = ["PAR3", "FTR", "AST_PCT", "REB_PCT", "BLK_36", "USG_PCT"]`
  - `k_sec(X: np.ndarray, k_araligi: tuple[int, int], random_state: int) -> tuple[int, dict[int, float]]` — kapalı aralıktaki her k için silüet skoru (örneklem: en fazla 5000 satır, `random_state` ile); en yüksek skorlu k.
  - `tipleri_bul(df: pd.DataFrame, k_araligi: tuple[int, int], random_state: int) -> tuple[pd.DataFrame, pd.DataFrame]` — (1) girdinin kopyası + `TIP` (int) ve `TIP_ADI` (str); öznitelikleri eksik satırlar atılır. (2) profil tablosu: index `TIP`, sütunlar `TIP_ADI`, her öznitelik ortalaması, `N`, `ORNEK_OYUNCULAR` (tipin merkeze en yakın, 2015 sonrası, farklı 3 oyuncu adı, `", "` ile birleşik).
  - `tip_adi_ver(profil: pd.DataFrame) -> dict[int, str]` — kural tabanlı, deterministik isimlendirme (builder'a bırakılan: isimler). Öneri: z-skorlu profilde en belirgin iki özelliğe göre (yüksek REB_PCT+BLK_36 & yüksek PAR3 → "Üçlük atan uzun"; yüksek REB_PCT+BLK_36 & düşük PAR3 → "Klasik uzun"; yüksek AST_PCT+USG_PCT → "Top taşıyan yaratıcı"; yüksek PAR3 & düşük USG_PCT → "3-and-D / spot-up"; yüksek USG_PCT & FTR → "Hücum odaklı skorer"; geri kalan → "Rol oyuncusu"). Aynı ad iki tipe düşerse sonuna " (2)" eklenir.
  - `tip_paylari(df: pd.DataFrame) -> pd.DataFrame` — index `SEZON_YIL`, sütunlar `TIP_ADI`, değerler o sezondaki oyuncu payı (satır toplamı 1).
  - `tipler_yolu() -> Path` → `reports/tipler.json`; `tipler_kaydet(profil, paylar, skorlar, yol) -> None` JSON: `{"k": int, "silhouette": {k: skor}, "profil": [...], "paylar": {"yillar": [...], "seriler": {ad: [...]}}}`.
- Öznitelikler `StandardScaler` ile ölçeklenir; `KMeans(n_clusters=k, n_init=10, random_state=random_state)`.

- [ ] **Step 1: Failing tests:** `test_deterministik` (aynı girdi iki çağrıda aynı `TIP`), `test_k_araliginda` (dönen k ∈ [4, 8]), `test_belirgin_kumeler_bulunur` (üç ayrık Gauss kümesi, `k_araligi=(2,5)` → k=3), `test_paylar_toplami_bir`, `test_nan_satirlar_atilir`, `test_adlar_benzersiz`.
- [ ] **Step 2:** `pytest tests/test_tipler.py -v` → FAIL.
- [ ] **Step 3:** `src/tipler.py`'yi yaz; duman listesine ekle.
- [ ] **Step 4:** PASS; lint 0.
- [ ] **Step 5:** Commit: `"tipler: KMeans oyuncu tipleri ve sezon paylari"`.

### Task 5: Verim modeli, test koruması, SHAP ve karşı-olgusal (`src/verim_model.py`)

**Files:**
- Create: `src/verim_model.py`
- Test: `tests/test_verim_model.py`

**Interfaces:**
- Consumes: `oyuncu_oznitelikleri`, `filtrele`; config `bolme`, `verim`, `model.random_state`.
- Produces:
  - `zamansal_bol(df: pd.DataFrame, bolme: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]` — (eğitim ≤ `egitim_son_yil`, doğrulama kapalı aralık, test kapalı aralık).
  - `model_verisi(df: pd.DataFrame, hedef: str, oznitelikler: list[str]) -> tuple[pd.DataFrame, pd.Series]` — hedefi NaN olan satırları atar; öznitelik NaN'ları kalır.
  - `baseline_tahminleri(egitim, degerlendirme, hedef, oznitelikler, alphalar, random_state) -> dict[str, np.ndarray]` — `"sezon_ortalamasi"`: değerlendirme satırının sezonundaki eğitim ortalaması değil, **eğitim setinin genel ortalaması** (gelecek sezon bilgisi kullanılmaz); `"ridge"`: eğitimde fit edilen medyan doldurma + `StandardScaler` + Ridge, alpha doğrulamada seçilir.
  - `lgbm_ayarla(egitim, dogrulama, hedef, oznitelikler, izgara: dict, random_state) -> tuple[lgb.LGBMRegressor, dict]` — ızgara × erken durdurma, doğrulama MAE'sine göre en iyi; dönen dict `{"num_leaves", "learning_rate", "best_iteration", "dog_mae"}`. `verbose=-1`.
  - `metrikler(y, tahmin) -> dict[str, float]` — `MAE`, `RMSE`, `R2`.
  - `test_bayragi_yolu() -> Path` → `reports/test_kullanildi.flag`; `test_degerlendir(model, parametreler: dict, test, hedef, oznitelikler, bayrak_yolu) -> dict` — bayrak yoksa `{hedef: parametreler}` JSON'u yazar; varsa ve o hedef için kayıtlı parametre farklıysa `RuntimeError` fırlatır; aynıysa yeniden hesaplar.
  - `tum_veride_egit(df, hedef, oznitelikler, parametreler, random_state) -> lgb.LGBMRegressor` — `n_estimators = best_iteration`, 2000-2025 tamamı.
  - `shap_onemleri(model, X: pd.DataFrame, n: int = 2000, random_state=42) -> pd.DataFrame` — sütunlar `OZNITELIK`, `ORT_ABS_SHAP`, azalan.
  - `kismi_bagimlilik(model, X: pd.DataFrame, sutun: str, izgara: np.ndarray) -> pd.DataFrame` — sütunlar `DEGER`, `ORT_TAHMIN`.
  - `karsi_olgusal(model, satirlar: pd.DataFrame, oznitelikler, artis: float) -> pd.DataFrame` — sütunlar `PLAYER_NAME`, `SEZON_YIL`, `PAR3`, `PAR3_YENI` (= clip(PAR3+artis, 0, 1)), `TAHMIN`, `TAHMIN_YENI`, `FARK`.
  - `verim_calistir(df: pd.DataFrame, ayar: dict) -> dict` — her hedef için: filtrele → böl → baseline'lar + LightGBM doğrulama metrikleri → test bir kez → tüm veride yeniden eğit → SHAP, `PAR3` kısmi bağımlılığı (ızgara 0-0,8, 0,05 adım) → karşı-olgusal (2025 sezonu, oyuncu seçimi notebook'tan `oyuncular: list[str]` parametresiyle; parametre yoksa 2025'te dakikası en yüksek 6 oyuncu + "ortalama oyuncu" = 2025 öznitelik medyanı satırı). `reports/verim_metrikler.json` ve `reports/karsi_olgusal.json` yazar ve aynı içeriği döndürür. JSON şeması: `{hedef: {"dogrulama": {model: metrik}, "test": {model: metrik}, "parametreler": {...}, "shap": [[ad, deger]...], "kismi": [[deger, tahmin]...]}}` ve `{hedef: [satır dict...]}`.

- [ ] **Step 1: Failing tests:**
  - `test_bolme_ayrik` (üç kümenin yılları ayrık; 2020-2022 ve 2023-2025 tam).
  - `test_hedef_nan_atilir` (`FG2_PCT` NaN satırları `model_verisi` sonucunda yok).
  - `test_ridge_nan_ozniteliklerle_calisir` (`USG_PCT` NaN içeren eğitim/değerlendirme → tahminlerde NaN yok).
  - `test_lgbm_sentetik_iliskiyi_ogrenir` (`TS = 0.5 + 0.1·PAR3 + gürültü(0.005)` → doğrulama MAE `sezon_ortalamasi`nınkinden küçük).
  - `test_test_bayragi_farkli_parametreyi_reddeder` (tmp_path; ilk çağrı yazar, aynı parametre ikinci çağrı geçer, farklı `num_leaves` → `RuntimeError`).
  - `test_karsi_olgusal_kirpilir` (`PAR3=0.95`, artis 0.10 → `PAR3_YENI == 1.0`; `PAR3=0.2` → `0.3`).
  - `test_kismi_bagimlilik_monoton_sentetik` (yukarıdaki sentetik ilişkide `ORT_TAHMIN` ızgara boyunca genel olarak artar: son değer > ilk değer).
- [ ] **Step 2:** `pytest tests/test_verim_model.py -v` → FAIL.
- [ ] **Step 3:** `src/verim_model.py`'yi yaz; duman listesine ekle.
- [ ] **Step 4:** PASS; lint 0.
- [ ] **Step 5: "Çok iyi" alarmı:** `verim_calistir`, herhangi bir hedefte LightGBM doğrulama `R2 > 0.90` ise `LOG.warning("Sızıntı şüphesi ...")` basar ve sonuç dict'ine `"alarm": true` yazar (test: `test_alarm_bayragi`, sentetik gürültüsüz ilişkiyle `alarm` true). Öznitelik listesinde hedefi doğrudan içeren sütun (`EFG_PCT`, `PTS`, `FGM`, `FG3M`) olmadığını doğrula.
- [ ] **Step 6:** Commit: `"verim_model: LightGBM, baseline'lar, test korumasi, SHAP, karsi-olgusal"`.

### Task 6: Notebook (`notebooks/ucluk_devrimi.ipynb`)

**Files:**
- Create: `notebooks/ucluk_devrimi.ipynb`
- Modify: `pytest.ini` (marker zaten var: `rapor`)
- Test: `tests/test_notebook.py` (`@pytest.mark.rapor`)

**Interfaces:**
- Consumes: Görev 2-5'in tüm public fonksiyonları; `src.veri_topla.ham_birlesik_yolu`; `src.ayarlar`.
- Produces (sitenin okuduğu dosyalar):
  - `reports/lig_sezon.csv` (Görev 2 tablosu)
  - `reports/hacim.csv` (`hacim_esikleri`), `reports/donem_liderleri.csv`
  - `reports/tipler.json` (Görev 4 şeması)
  - `reports/verim_metrikler.json`, `reports/karsi_olgusal.json` (Görev 5)
  - `reports/bulgular.json`: `{"par3_ilk": float, "par3_son": float, "fg3a100_ilk": float, "fg3a100_son": float, "ilk_yil": 2000, "son_yil": 2025, "esik_ust_yil": int|null (lig SUT_BASI_3 > SUT_BASI_2 olan ilk sezon), "satir": int, "oyuncu_sezon_filtreli": int}`
  - `reports/figures/*.png` (notebook içi görseller; `matplotlib.use("Agg")` gerekmez çünkü nbconvert başsız çalışır, ama `savefig` ile kaydet)
- Hücre yapısı spec §6.2'deki 8 bölüm; her bölüm bir markdown anlatım hücresi + kod hücresi. Kod hücreleri yalnızca `src/` fonksiyonlarını çağırır, yeni hesaplama mantığı içermez (grafik çizimi hariç). İlk kod hücresi proje kökünü `sys.path`'e ekler ve çalışma dizinini köke alır (`Path.cwd().parent` eğer `notebooks/` içindeyse).
- Bölüm 2 metni şunları içermeli: %33,3 üçlük = %50 iki sayılık eşiği; TS% formülünün üçlüğü mekanik olarak ödüllendirdiği; bu yüzden ikinci hedefin 2P% olduğu.
- Bölüm 7 metni: "ilişkisel, nedensel değil" uyarısı.
- Bölüm 6: doğrulamada LightGBM'in R² > 0,90 çıkması halinde notebook bir uyarı markdown'u değil, `logging.warning` basar ve KARARLAR.md'ye not düşülür.

- [ ] **Step 1: Failing test** `tests/test_notebook.py`:

```python
@pytest.mark.rapor
def test_notebook_ciktilari():
    r = KOK_DIZIN / "reports"
    for ad in ["lig_sezon.csv", "hacim.csv", "donem_liderleri.csv", "tipler.json",
               "verim_metrikler.json", "karsi_olgusal.json", "bulgular.json"]:
        assert (r / ad).stat().st_size > 0
    nb = nbformat.read(KOK_DIZIN / "notebooks/ucluk_devrimi.ipynb", as_version=4)
    kod = [h for h in nb.cells if h.cell_type == "code"]
    assert all(h.get("outputs") is not None for h in kod)
    assert not any(o.get("output_type") == "error" for h in kod for o in h.outputs)
    b = json.loads((r / "bulgular.json").read_text(encoding="utf-8"))
    assert b["par3_son"] > b["par3_ilk"]
```
- [ ] **Step 2:** `pytest -m rapor tests/test_notebook.py` → FAIL.
- [ ] **Step 3:** Notebook'u yaz (nbformat ile bir kerelik üretici betik scratchpad'de kullanılabilir; repoya yalnızca `.ipynb` girer).
- [ ] **Step 4:** `./make notebook` → exit 0, ardından `pytest -m rapor tests/test_notebook.py` → PASS.
- [ ] **Step 5: Makullük kontrolü (elle, çıktıyı okuyarak):** PAR3 2000 ≈ 0,15-0,20, 2025 ≈ 0,38-0,45 civarı mı? Dönem liderlerinde son dönemlerde Curry/Harden/Lillard gibi bilinen şutörler var mı? Kümelerden biri "üçlük atan uzun" profili mi ve payı zamanla artıyor mu? LightGBM doğrulamada Ridge'i ve ortalamayı yeniyor mu (yenmiyorsa dürüstçe raporla, hata değil)? Sonuçları `logs/ilerleme.md`'ye yaz.
- [ ] **Step 6:** Commit (notebook çıktılarıyla + `reports/`): `"notebook: ucluk devrimi analizi"`.

### Task 7: Web sitesi

**Files:**
- Modify: `src/web_sitesi.py` (baştan), `site/sablon.html` (baştan; mevcut CSS değişkenleri, fontlar, favicon, karanlık tema ve SVG çizim yaklaşımı korunur), `site/index.html` (üretilir)
- Test: `tests/test_web_sitesi.py`

**Interfaces:**
- Consumes: Görev 6 `reports/` dosyaları; `config.yaml` `site.notebook_url`.
- Produces:
  - `site_verisi(lig: pd.DataFrame, hacim: pd.DataFrame, liderler: pd.DataFrame, tipler: dict, metrik: dict, karsi: dict) -> dict` — anahtarlar `"lig"` (yıl + `PAR3, FG3A_100, TS_PCT, PTS_100, SUT_BASI_2, SUT_BASI_3, FG3_PCT, FG2_PCT` serileri), `"hacim"`, `"liderler"`, `"tipler"`, `"modeller"`, `"shap"`, `"kismi"`, `"karsi"`.
  - `site_olustur() -> Path` — yer tutucuları doldurur; şablonda olmayan bir yer tutucu `ValueError`; dolduruldıktan sonra `__[A-Z_]+__` deseni kalırsa `ValueError`.
  - Yer tutucular: `__PAR3_ILK__`, `__PAR3_SON__`, `__FG3A100_ILK__`, `__FG3A100_SON__`, `__ESIK_YIL__`, `__SATIR__`, `__N_FILTRELI__`, `__K__`, `__NOTEBOOK_URL__`, `__VERI__`. Sayılar Türkçe biçimde (`_virgul`, `_binlik` korunur; yüzdeler `%38,7` gibi).
- Sayfa bölümleri ve başlık: spec §6.4'teki 9 bölüm, `<title>NBA Üçlük Devrimi</title>`. Grafikler (JS ile SVG): PAR3 ve FG3A_100 çizgisi; SUT_BASI_2 vs SUT_BASI_3 iki çizgi; TS_PCT ve PTS_100; hacim eşikleri üç çizgi; tip payları yığılmış alan; SHAP yatay çubuk; PAR3 kısmi bağımlılık çizgisi (her hedef için). Tablolar: dönem liderleri, model metrikleri (doğrulama + test), karşı-olgusal. "Bu nasıl yapıldı" bölümü notebook bağlantısını ve `make kur`, `make hepsi` komutlarını gösterir. "Sınırlar" bölümü: şut konumu yok, 2000 öncesi yok, nedensellik yok, lig toplamı yaklaşımı (oyuncu toplamlarından).

- [ ] **Step 1: Failing tests** (`@pytest.mark.rapor` olanlar gerçek `reports/` ister; `site_verisi` testi sentetik dict'lerle normal birim testi):
  - `test_site_verisi_anahtarlari` (sentetik girdilerle tüm anahtarlar var, `lig` serileri yıl sayısıyla aynı uzunlukta).
  - `test_eksik_yer_tutucu_hata` (tmp şablon + monkeypatch `SITE_DIZIN` → `ValueError`).
  - `@pytest.mark.rapor test_site_uretildi`: `site/index.html` var; `__` ile başlayan yer tutucu kalmamış; `"NBA Üçlük Devrimi"` ve `notebook_url` geçiyor; `"Sayı Projeksiyonları"`, `"2026-27"` geçmiyor.
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** `src/web_sitesi.py` ve `site/sablon.html`'i yaz.
- [ ] **Step 4:** `./make site` → exit 0; testler PASS; lint 0.
- [ ] **Step 5:** Görsel kontrol: `site/index.html`'i yerelde aç (tarayıcı), açık ve koyu temada grafiklerin çizildiğini, mobil genişlikte (375 px) yatay kaydırma olmadığını kontrol et; konsol hatası yok.
- [ ] **Step 6:** Commit: `"site: ucluk devrimi sayfasi"`.

### Task 8: Belgeler ve son doğrulama

**Files:**
- Modify (baştan yaz): `CLAUDE.md`, `İskelet.md`, `.claude/agents/Agent.md`, `README.md`
- Modify (ekle): `KARARLAR.md`, `logs/ilerleme.md`
- Modify (sıfırla): `logs/DURUM.md`; `logs/FINAL_RAPOR.md` yeni projeye göre yeniden yazılır.

**Interfaces:**
- Consumes: tüm `reports/` çıktıları (README'deki her sayı buradan).

- [ ] **Step 1:** `CLAUDE.md`: proje özeti (yeni amaç), alan bilgisi (üçlük matematiği, TS% mekaniği, hayatta kalma ve seçim etkisi, kısa sezonlar, lig toplamı yaklaşımı), fazlar = bu plandaki görevler, kod standartları (aynı), komutlar (yeni Makefile hedefleri), kesin yasaklar (test setini ayar için kullanmak, `data/raw` silmek, `git push`, nedensellik iddiası).
- [ ] **Step 2:** `İskelet.md`: klasör yapısı, modül arayüzleri (Görev 2-7 Interfaces blokları), veri sözleşmesi (`birlesik_ham.csv`), config, README şablonu, sınırlar (kapsam dışı: şut konumu, play-by-play, 2000 öncesi, tahmin modeli, derin öğrenme), varsayılan kararlar, test kataloğu.
- [ ] **Step 3:** `.claude/agents/Agent.md`: döngü ve limitler korunur; kapı tablosu yeni projeye göre (K1 make hedefi, K2 testler, K3 lint, K4 veri sözleşmesi, K5 "çok iyi" alarmı, K6 bölme, K7 LightGBM doğrulamada baseline'ları yeniyor (hedef, zorunlu değil), K8 test koruması, K9 sınırlar, K10 çıktılar); makullük soruları (PAR3 trendi, bilinen şutörler, nedensellik dili). Agent tanımı (`description`) PPG yerine üçlük devrimi.
- [ ] **Step 4:** `README.md`: başlık, tek paragraf hikâye, ana bulgular (bulgular.json ve verim_metrikler.json'dan), yöntem, notebook bağlantısı, site bağlantısı yeri, tekrar üretme (`make kur`, `make hepsi`), sınırlar, klasör yapısı.
- [ ] **Step 5:** `KARARLAR.md`'ye ekle: pivot kararı, OFF_RATING'in hedeften çıkarılması, payda (hücum) kararı, LightGBM'in sabit yorumlama modeli olması, PNG yerine JSON+SVG site grafikleri.
- [ ] **Step 6: Temiz durumdan tam çalışma:** `reports/` ve `site/index.html` ve `data/processed/` sil (`data/raw` hariç; `reports/test_kullanildi.flag` da silinir — aynı ayarlarla yeniden üretim serbest), sonra `./make hepsi` → exit 0; `./make test-tam` → 0 başarısız; `./make lint` → 0. Çıktıları oku ve `logs/DURUM.md`'ye kapı sonuçlarını yaz.
- [ ] **Step 7:** `git status` ile proje dışı/kapsam dışı değişiklik olmadığını kontrol et. Commit: `"belgeler: ucluk devrimi icin CLAUDE.md, Iskelet.md, Agent.md, README"`.
