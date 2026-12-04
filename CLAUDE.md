# CLAUDE.md — NBA Üçlük Devrimi Projesi

> Bu dosya Claude Code tarafından her oturumda otomatik okunur.
> Klasör yapısı, modül arayüzleri ve proje sınırları: **İskelet.md**
> Otonom çalışma döngüsü (tasarla → uygula → kontrol et → düzelt → yeniden tasarla): **.claude/agents/Agent.md**

@İskelet.md
@.claude/agents/Agent.md

---

## 1. Proje Özeti

**Soru:** 2000'lerden bu yana artan üçlük sayısı oyunun verimliliğini, ligin yapısını ve oyunun
matematiğini nasıl değiştirdi? Hem lig geneli hem oyuncular üzerinden.

- **Veri:** 2000-01 → 2025-26 normal sezonları (`SEZON_YIL` = 2000 … 2025), nba_api
  `LeagueDashPlayerStats` (`Base` + `Advanced`, PerGame), `data/raw/` önbelleğinden; şut haritası
  için `LeagueDashTeamShotLocations` (takım × bölge toplamları, K-036); üçlüğü en çok kullanan
  30 oyuncunun şut koordinatları için `ShotChartDetail` (K-037, K-039); resmi lig toplamları ve
  1979-80'e uzanan tarihçe için franchise başına `TeamYearByYearStats`, resmi hücum sayısı için
  `LeagueDashTeamStats` (K-040, K-041); 5 ft mesafe dilimleri ve tüm oyuncuların bölge toplamları
  için `LeagueDashTeamShotLocations` / `LeagueDashPlayerShotLocations` (K-043). 1996-97 →
  1999-00 oyuncu-sezonları ayrı tutulur (`birlesik_erken.csv`) ve yalnızca betimsel grafiklerde
  kullanılır (K-046).
- **Gözlem birimi:** oyuncu-sezon satırı (`PLAYER_ID`, `SEZON_YIL`); lig analizleri resmi takım
  toplamlarından türetilen sezon tablosudur (`lig_sezon.csv`, tarihçe `lig_tarihce.csv`).
- **Çıktılar:** `notebooks/ucluk_devrimi.ipynb` (hikâye + ML, çıktılarıyla commit edilir),
  `reports/` (sayılar ve grafikler), `site/ucluk-devrimi.html` (Vercel'de statik sunulan analiz
  sayfası; kök `site/index.html` blog düzenindeki ana sayfadır, K-049).
- **Altın kural:** Sitede, README'de veya notebook metninde bir proje dosyasından gelmeyen,
  elle yazılmış sayı olmaz. Model sonuçları **ilişkiseldir, nedensel değildir**; öyle sunulur.
- **NBA Günlüğü (K-047):** `blog/yazilar/*.md` → `site/blog/` (`src/blog.py`, `make site` /
  `make blog`). Yazılar kullanıcının kişisel notlarıdır; altın kural ve `anlati_kontrol` analiz
  sayfası içindir, günlüğe uygulanmaz. Ajan kullanıcı adına yazı yazmaz ve taslak yayınlamaz.
- **Diğer projeler (K-051):** `projeler/fantezi` ve `projeler/altust` ayrı NBA projeleridir; kendi
  CLAUDE.md'leri, testleri ve Vercel projeleri vardır. Bu dosyanın kuralları (altın kural,
  `anlati_kontrol`, fazlar) onlara uygulanmaz; onlarda çalışırken kendi CLAUDE.md'lerini oku.
- **Geçmiş:** Proje önce gelecek sezon sayı ortalaması (PPG) tahmini yapıyordu; 2026-11-22'de
  kullanıcı kararıyla bu amaç tamamen kaldırıldı (K-026). Git geçmişi eski hâli saklar. Depo adı
  hâlâ `Nba_PPG_Tahmin`; yeniden adlandırmak kullanıcının kararıdır.

**Proje sahibi:** Bilgisayar mühendisliği son sınıf öğrencisi. Bu bir portföy projesi:
kod okunaklı olmalı, her önemli karar gerekçesiyle belgelenmeli, README ve site bir işe
alımcının 5 dakikada anlayacağı netlikte olmalı.

**Başarı tanımı (öncelik sırasıyla):**
1. Uçtan uca tekrar üretilebilir pipeline (`make hepsi` tek komutla veri → notebook → site)
2. Zamana göre doğru bölünmüş, test setini bir kez kullanan değerlendirme
3. Dürüst anlatım: nedensellik iddiası yok, TS%'nin üçlükle mekanik bağı açıkça anlatılıyor,
   her sayı `reports/` dosyalarından geliyor
4. LightGBM doğrulamada baseline'ları (Ridge, eğitim ortalaması) yeniyor (hedef; yenemezse
   ya da testte yenemezse dürüstçe raporla)
5. Okunur notebook ve site: her bölüm bir soru, bir grafik, bir yorum

---

## 2. Çalışma Modu: OTONOM

- **Kullanıcıya soru sorma, onay bekleme, ara rapor için durma.**
- Belirsizlikte önce İskelet.md'deki **Varsayılan Kararlar** tablosuna bak.
  Orada yoksa en basit ve savunulabilir seçeneği seç, `KARARLAR.md`'ye gerekçesiyle yaz, devam et.
- Her oturumun başında `logs/DURUM.md` dosyasını oku ve kaldığın yerden devam et.
- Çalışma döngüsü ve kalite kapıları Agent.md'de tanımlı. **Kontrol kapıları geçmeden bir
  fazı bitmiş sayma, bir sonraki faza geçme.**
- Tek meşru durma sebepleri Agent.md §7'de listeli (proje tamamlandı veya aşılamaz engel).

---

## 3. Alan Bilgisi (Analizin ve Kontrollerin Dayandığı Basketbol Gerçekleri)

Bu bilgiler hem analiz tasarımını hem de "sonuç mantıklı mı?" kontrollerini yönlendirir.

1. **Şut matematiği:** Şut başına beklenen sayı = isabet × değer: 2'lik için `2P% × 2`, 3'lük
   için `3P% × 3`. %33,3 isabetli üçlük (1,0 sayı) %50 isabetli ikilikle aynı getiriyi sağlar.
   Lig 3P%'si 2000'den beri ~%35-37 bandında; devrim isabetten değil, zaten verimli olan şutun
   çok daha sık seçilmesinden geldi.
2. **TS% mekaniği:** `TS% = PTS / (2 × (FGA + 0,44 × FTA))`. Üçlük 3 sayı olduğu için formül
   üçlüğü tanım gereği ödüllendirir; 3PAr ile TS% arasındaki pozitif ilişkinin bir kısmı
   mekaniktir. Bu yüzden ikinci model hedefi **2P%**'dir (üçlükle mekanik bağı yok).
   `EFG_PCT`, `PTS`, `FGM`, `FG3M`, `FG_PCT` hedefi doğrudan içerdiği için öznitelik olamaz.
3. **OFF_RATING oyuncu verimi değildir:** Advanced tablosundaki `OFF_RATING`, oyuncu sahadayken
   takımın 100 hücumda attığı sayıdır. Model hedefi olarak kullanılmaz (K-027).
4. **Lig toplamları resmi takım toplamlarıdır (K-040):** her franchise'ın yıllık toplamları
   toplanır; hücum `HUCUM = FGA − OREB + TOV + 0,44 × FTA` ile tahmin edilir (resmi POSS'tan
   %1-2 yüksek, tarihçe boyunca tek ölçü için korunur), tempo = hücum / takım maçı. Oyuncu
   satırlarının toplamı takım top kayıplarını içermez; yalnızca karşılaştırma için kullanılır.
   API 1979-80 → 1981-82 için FGA/FG3A vermez: bu sezonlarda yalnızca isabet ve sayıya dayanan
   ölçüler vardır (K-041). Oyuncu analizleri, kümeleme ve model 2000-01'de başlar; grafikler
   oyuncu verisinin başladığı 1996-97'ye uzanır, o sezonlar mevcut tiplere sonradan atanır ve
   metindeki karşılaştırmalar 2000-01'den kalır (K-046).
5. **Şut konumu (K-036, K-037, K-043):** lig geneli beş bölge ve 5 ft mesafe dilimleri takım
   toplamlarından; her oyuncu-sezonun bölge toplamları ve en çok üçlük deneyen 30 oyuncunun tek tek
   şutları var (bu 30 oyuncu ligi temsil etmez). Model yalnızca 2'lik / 3'lük ayrımını görür (test
   seti bir kez kullanıldı). 2P% değişimi bileşim + bölge içi isabet olarak ayrıştırılır; bölge
   içi isabetin nedeni ayrıştırılmaz. Bölge verisi 1996-97'de başlar ve kısa çizgiyi tanımaz:
   bölgeye dayanan grafikler (ısı haritası, oyuncu bölgeleri, şut koordinatları) 1997-98'den,
   geometrik mesafe dilimleri 1996-97'den başlar (K-046).
5a. **Doğal deney (K-042):** üçlük çizgisi 1994-95 → 1996-97 arası 22 ft'ti. Açılıp kapanan bu
   kural üçlüğün maliyeti ile denenme sıklığı arasındaki bağ için nedensel kanıttır; nedensel dil
   yalnızca bu bağ için ve sınırlarıyla (diğer kural değişiklikleri, kontrol ligi yok) kullanılır.
6. **Seçim ve ters nedensellik:** Oyuncu analizleri GP ≥ 20 ve MIN ≥ 10 ile sınırlı; sonuçlar
   anlamlı süre alan oyuncular için geçerlidir. İyi şutörler daha çok üçlüğe yönlendirilir:
   3PAr ile verim arasındaki ilişki rol seçimini ve ters nedenselliği içerir.
7. **Lig geneli kayma:** Ligin tamamının verimi yıllar içinde arttı; `SEZON_YIL` bu bağlamı
   taşır ve modelin tek başına en büyük SHAP payına sahiptir. Ağaç modelleri eğitim yıllarının
   dışına ekstrapolasyon yapamaz; bu yüzden yorumlama (SHAP, kısmi bağımlılık, karşı-olgusal)
   tüm yıllarda yeniden eğitilmiş modelle yapılır (K-029).
8. **Kısa sezonlar:** 2011-12 (lokavt), 2019-20 (pandemi kesintisi), 2020-21 (72 maç). Oranlar
   toplamlardan hesaplandığı için ölçek sorunu yok; yorumlarda anılır.
9. **Takas edilen oyuncular:** Aynı sezonda birden fazla takımda oynayanlar GP ağırlıklı tek
   satırda birleştirilir; (`PLAYER_ID`, `SEZON_YIL`) benzersizdir.
10. **Makullük sınırları:** Her sezon için lig 3P% 0,30-0,40 · lig TS% 0,50-0,60 · şut başına
    sayı 0,9-1,2 · 100 hücumda sayı 95-120. 3PAr 2000'de ~0,15-0,20, 2025'te ~0,38-0,45.
    Dönem liderlerinde son dönemlerde bilinen şutörler (Curry, Harden, Lillard…) görünmeli.
    Model doğrulama R² > 0,90 ise sızıntı şüphesi (Agent.md §6).

---

## 4. Fazlar

Her faz için: **Görevler → Çıktılar → Bitti Tanımı (DoD)**. DoD'deki her madde bir komutla
doğrulanır. Komut çalıştırılıp çıktı okunmadan madde "tamam" işaretlenmez. Fazlar uygulama
planının görevleriyle birebir eşleşir (`docs/superpowers/plans/2026-11-22-ucluk-devrimi.md`).

### Faz 0 — PPG'yi kaldır, iskeleti kur (Görev 1)
- **Görevler:** Eski PPG modüllerini, testlerini, raporlarını ve `models/`'ı sil; `config.yaml`,
  `requirements.txt` (jupyter, nbformat, ipykernel; streamlit yok), `Makefile` hedeflerini yeni
  projeye göre güncelle; sentetik `conftest.py` yeni sözleşmeye uysun.
- **Çıktılar:** `data/processed/birlesik_ham.csv` üreten `make veri`, import edilebilir `src/`.
- **DoD:** `make test` · `make test-veri` · `make lint` exit 0.

### Faz 1 — Lig geneli tablo ve şut matematiği (Görev 2)
- **Görevler:** `src/lig.py`: Σ(maç başı × GP) toplamları, hücum, PAR3, FG3A_100, PTS_100, TS%,
  şut başına beklenen sayı (2'lik, 3'lük, genel).
- **Çıktılar:** `lig_sezon_tablosu()`, `reports/lig_sezon.csv` (notebook yazar).
- **DoD:** `tests/test_lig.py` geçer · gerçek veri makullük testleri (`test_veri.py`) geçer.

### Faz 2 — Oyuncu düzeyi öznitelikler (Görev 3)
- **Görevler:** `src/oyuncu.py`: filtre, PAR3 / FTR / FG2_PCT / BLK_36 (payda 0 → NaN, inf yok),
  hacim eşikleri, GP ağırlıklı dönem liderleri.
- **DoD:** `tests/test_oyuncu.py` geçer · lint 0.

### Faz 3 — Oyuncu tipleri (Görev 4)
- **Görevler:** `src/tipler.py`: standartlaştırılmış 6 öznitelikle KMeans, k ∈ [4, 8] silüetle,
  kural tabanlı deterministik adlandırma, sezon başına tip payları.
- **Çıktılar:** `reports/tipler.json`.
- **DoD:** `tests/test_tipler.py` geçer (determinizm, k aralığı, paylar toplamı 1, benzersiz ad).

### Faz 4 — Verim modeli (Görev 5)
- **Görevler:** `src/verim_model.py`: TS_PCT ve FG2_PCT için zamansal bölme (eğitim ≤ 2019,
  doğrulama 2020-2022, test 2023-2025), baseline'lar (eğitim ortalaması, Ridge), LightGBM ızgara +
  erken durdurma (yalnız doğrulamayla), test bir kez ve bayrakla korumalı, tüm yıllarda yeniden
  eğitim, SHAP, PAR3 kısmi bağımlılığı, karşı-olgusal (PAR3 + 0,10, [0, 1]'e kırpılır).
- **Çıktılar:** `reports/verim_metrikler.json`, `reports/karsi_olgusal.json`,
  `reports/test_kullanildi.flag`.
- **DoD:** `tests/test_verim_model.py` geçer · bayrak farklı parametreyi reddediyor · alarm yok.

### Faz 5 — Notebook (Görev 6)
- **Görevler:** `notebooks/ucluk_devrimi.ipynb`: 8 bölüm (giriş, matematik, lig, oyuncular,
  tipler, model, karşı-olgusal, sonuç ve sınırlar). Kod hücreleri yalnızca `src/` çağırır ve
  grafik çizer. `make notebook` yerinde, çıktılarıyla çalıştırır.
- **Çıktılar:** `reports/` altındaki tüm CSV/JSON'lar, `reports/bulgular.json`,
  `reports/figures/*.png`.
- **DoD:** `make notebook` exit 0 · `tests/test_notebook.py` geçer · hata çıktısı yok · çıktılarda
  yerel mutlak yol yok · makullük soruları (Agent.md §10).

### Faz 6 — Web sitesi (Görev 7)
- **Görevler:** `src/web_sitesi.py` + `site/sablon.html` → `site/ucluk-devrimi.html`: 9 bölüm, grafikler
  JSON'dan tarayıcıda SVG (koyu tema), sayılar yer tutuculardan, `anlati_kontrol` sabit metin
  iddialarını verilere karşı denetler.
- **DoD:** `make site` exit 0 · `tests/test_web_sitesi.py` geçer · tarayıcıda grafikler çizili,
  375 px'te yatay kaydırma yok, konsol hatası yok.

### Faz 7 — Belgeler ve son doğrulama (Görev 8)
- **Görevler:** CLAUDE.md, İskelet.md, Agent.md, README yeni projeye göre; `KARARLAR.md`'ye
  kararlar; temiz durumdan tam çalışma.
- **DoD:** `reports/`, `site/ucluk-devrimi.html`, `data/processed/` silinmiş halden `make hepsi` exit 0 ·
  `make test-tam` 0 başarısız · `make lint` 0 · sayılar commit edilmiş sürümle aynı ·
  `logs/FINAL_RAPOR.md` yazıldı.

---

## 5. Kod Standartları

- Python 3.11 uyumlu (venv 3.12, K-001), tip ipuçları zorunlu, her public fonksiyonda Türkçe docstring.
- Değişken ve sütun adları Türkçe karakter içermez (`SEZON_YIL`, `PAR3`, `tip_paylari`).
- Sabit değerler koda gömülmez; `config.yaml`'dan okunur (`src/ayarlar.py`).
- Rastgelelik: her yerde `random_state = 42`.
- `print` yerine `logging`. Hata yutma (`except: pass`) yasak.
- Fonksiyonlar mümkün olduğunca saf: DataFrame alır, yeni DataFrame döndürür, girdiyi değiştirmez.
- Hesaplama mantığı `src/`'de yaşar ve test edilir; notebook anlatır, çağırır ve çizer.
  Doğruluğun kaynağı `src/` + `make`'tir.
- Notebook'ta `src` logger'ları WARNING düzeyinde: yayımlanan çıktılarda yerel yol olmaz (K-032).
- Her faz sonunda git commit'i; çalışma dalına `git push` serbest (K-060). Zorla push
  (`--force`, `-f`) ve `master` dalına doğrudan push yok.

## 6. Komutlar

Windows'ta Git Bash'te `./make <hedef>` veya `make.bat <hedef>`; GNU make yoksa aynı Makefile
`mini_make.py` ile çalışır (K-002).

```
make kur        # sanal ortam + bağımlılıklar
make veri       # data/raw önbelleği → data/processed/birlesik_ham.csv, bolge_ham.csv, oyuncu_sut.csv
make notebook   # notebooks/ucluk_devrimi.ipynb'yi yerinde çalıştırır → reports/
make site       # reports/ → site/ucluk-devrimi.html + site/blog/ (günlük) + site/index.html (ana sayfa)
make blog       # yalnızca günlük: blog/yazilar/*.md → site/blog/
make test       # birim testleri (sentetik veri)
make test-veri  # gerçek veri testleri
make test-tam   # tüm testler (veri + rapor dahil)
make lint       # ruff (src, tests, mini_make.py)
make hepsi      # veri → notebook → site
```

## 7. Kesin Yasaklar (özet — tam liste İskelet.md §7)

- Testi geçirmek için testi zayıflatmak veya silmek.
- Test setini hiperparametre ayarı, model seçimi veya öznitelik seçimi için kullanmak; test
  sonucuna bakıp modele geri dönmek.
- Model sonuçlarını, kısmi bağımlılığı veya karşı-olgusalı nedensellik gibi sunmak.
- Sitede, README'de veya notebook metninde dosyadan gelmeyen sayı yazmak.
- `data/raw/` önbelleğini silmek; proje klasörü dışında dosya değiştirmek; zorla push veya
  `master`'a doğrudan push (K-060).
- Kullanıcıya soru sormak veya onay beklemek.
