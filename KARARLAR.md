# KARARLAR

Ajanın verdiği her karar ve gerekçesi (yalnızca eklenir).

## K-001 · Faz 0 · 2026-10-04
Durum: İskelet §7.4 Python 3.11 istiyor; makinede 3.11 yok (3.13 varsayılan, 3.12 `py -3.12`). Global kurulum yasak.
Karar: Sanal ortam `py -3.12 -m venv .venv` ile Python 3.12.6 üzerinde kuruldu. Kod 3.11 uyumlu yazılır (ruff `target-version = "py311"`).
Gerekçe: 3.11'e en yakın mevcut sürüm; bilimsel paket (lightgbm, shap, numba) uyumluluğu 3.13'ten daha olgun. 3.11 kurmak global kurulum gerektirir (yasak).
Alternatifler: Python 3.13 (reddedildi: shap/numba gibi paketlerde daha geç destek riski).

## K-002 · Faz 0 · 2026-10-04
Durum: `make` sistemde yok; global kurulum yasak, ağ yalnız PyPI + NBA API.
Karar: Gerçek, TAB girintili `Makefile` tek doğruluk kaynağı olarak yazıldı. Yanına (1) yalnız standart kütüphane kullanan `mini_make.py` (Makefile'ın kullandığı alt kümeyi — `:=`/`=`/`?=`, `$(VAR)`, `ifeq/ifneq/else/endif`, bağımlılıklar, `@`/`-` önekleri — yorumlayıp her tarif satırını ayrı bir bash sürecinde çalıştırır, ilk hatada çıkış kodunu döndürür), (2) Git Bash/Linux için çalıştırılabilir `./make` sarmalayıcısı (sistemde GNU make varsa onu, yoksa mini_make.py'yi çağırır), (3) cmd/PowerShell için `make.bat` eklendi. Tüm kapılar `./make <hedef>` ile çalıştırılır.
Gerekçe: PyPI'de GNU make sağlayan yaygın ve güvenilir bir paket bilinmiyor; küçük ve test edilebilir bir yorumlayıcı belirsiz bir paket bağımlılığından daha güvenli. GNU make olan makinede (Linux/macOS) `make hepsi` doğrudan aynı Makefile ile çalışır.
Alternatifler: `py-make` gibi PyPI paketleri (reddedildi: bakım/uyumluluk belirsiz); Makefile'ı tamamen Python betiğiyle değiştirmek (reddedildi: İskelet §5 Makefile ister).

## K-003 · Faz 0 · 2026-10-04
Durum: Windows'ta sanal ortam yolu `.venv/Scripts`, POSIX'te `.venv/bin`.
Karar: Makefile `ifeq ($(OS),Windows_NT)` ile `PY` değişkenini seçer (`.venv/Scripts/python.exe` / `.venv/bin/python`) ve venv'i Windows'ta `py -3.12`, diğerlerinde `python3` ile kurar. pip, pytest ve ruff hep `$(PY) -m ...` ile çağrılır.
Gerekçe: Tek Makefile iki platformda çalışır; `-m` kullanımı PATH bağımsızdır.

## K-004 · Faz 0 · 2026-10-04
Durum: requirements.txt sürümleri belirtilmemiş; tekrar üretilebilirlik başarı ölçütü #1.
Karar: Kurulan sürümler `==` ile sabitlendi (pandas 3.0.6, scikit-learn 1.9.1, lightgbm 4.7.0, shap 0.52.0 vb.). Ek olarak lint ayarları için `ruff.toml` (satır 100, py311) eklendi.
Gerekçe: Aynı sürümlerle `make kur` aynı ortamı üretir. Paket listesi İskelet §5 ile aynı, yeni paket eklenmedi.

## K-005 · Faz 0 · 2026-10-04
Durum: Windows konsolu/borusu cp1252 kodlaması kullanıyor; Türkçe log mesajları bozuluyor.
Karar: `src.ayarlar.loglama_kur()` ve `mini_make.py` stdout/stderr'i UTF-8'e yeniden yapılandırır (`errors="replace"`).
Gerekçe: Log okunabilirliği; hata yutmadan kodlama hatasını önler.

## K-006 · Faz 0 · 2026-10-04
Durum: config.yaml'a koddaki sabitler için ek anahtarlar gerekiyor (istek zaman aşımı, dizin yolları).
Karar: `veri.timeout_sn: 60` (Agent.md §8) ve `yollar` bölümü eklendi; İskelet §5'teki filtre/bölme değerleri değiştirilmedi.
Gerekçe: CLAUDE.md §5 "sabitler koda gömülmez".

## K-007 · Faz 0 · 2026-10-04
Durum: `data/raw/` önbelleği git'e eklenmeli mi?
Karar: Evet, `data/raw/` ve `data/processed/` depoya dahil (gitignore'da değil).
Gerekçe: İskelet §1 .gitignore içeriğini `.venv/, __pycache__/, models/*.joblib` olarak tanımlıyor; ham önbelleğin depoda olması API erişimi olmadan tekrar üretimi mümkün kılar.

## K-008 · Faz 1 · 2026-10-04
Durum: Veri toplama ve hedef üretimi iki modülde; ara dosya ve önbellek adlandırma.
Karar: Önbellek `data/raw/{Base|Advanced}_{yil}.csv` (API'nin ham çıktısı, tüm sütunlar). `src.veri_topla` birleşik tabloyu `data/processed/birlesik_ham.csv` ara dosyasına yazar, `src.hedef` onu okuyup `oyuncu_sezon.csv` üretir (ara dosya yoksa önbellekten yeniden kurar). `make veri` ikisini sırayla çalıştırır. `veri_topla` uzun çekimler için `--bas/--bit` ile parça parça çalıştırılabilir.
Gerekçe: Her modül `python -m` ile bağımsız çalışır; önbellek API'yi yalnızca bir kez çağırır.

## K-009 · Faz 1 · 2026-10-04
Durum: LeagueDashPlayerStats takas edilen oyuncuları zaten sezon başına tek satırda (son takım) veriyor; Advanced'ten hangi sütunlar alınacak?
Karar: Yine de İskelet §8'e uygun GP ağırlıklı `takaslari_birlestir` güvenlik adımı uygulandı (gerçek veride tekrar bulunmadı). Advanced'ten `USG_PCT, TS_PCT, EFG_PCT, AST_PCT, REB_PCT, PIE, PACE, OFF_RATING, DEF_RATING` alındı; eşleşmeyen oyuncu Base satırıyla kalır.
Gerekçe: Sözleşme benzersiz anahtar şart koşuyor; ek advanced sütunlar ileride EDA/öznitelik için kullanılabilir, modelin öznitelik listesi yine İskelet §4'tür.
Sonuç: 12.810 satır, her yıl 428-605 satır, 9.850 satırda HEDEF_PTS dolu; advanced sütunlarında eksik yok.

## K-010 · Faz 2 · 2026-10-04
Durum: Delta yöntemi ve EDA tanımlarının ayrıntıları.
Karar: (1) Çiftler: ardışık iki sezonda da GP ≥ 20 ve MIN ≥ 10 (t+1 değerlendirme filtresiyle tutarlı). (2) Yaş eğrisi: t yaşına göre ortalama (PTS_{t+1} − PTS_t), ≥ 30 gözlemli yaşlar; tepe yaş = kümülatif seviyenin en yüksek olduğu yaş. (3) Ortalamaya dönüş: PTS(t)−PTS(t−1) ile PTS(t+1)−PTS(t) arasındaki eğim. (4) Hayatta kalma: ertesi sezon veride olmayan oyuncuların yaş grubuna göre oranı ve PTS'si. EDA tüm yılları kullanır ama yalnızca betimseldir; modele/baseline'a giren yaş eğrisi `baseline.yas_egrisi_hesapla` ile yalnız eğitimden hesaplanacak.
Gerekçe: CLAUDE.md §3.1-3.4. Sonuç: tepe yaş 27; r(PTS)=0.865, r(MIN)=0.758, r(PTS_36)=0.857; dönüş eğimi −0.086.

## K-011 · Faz 3 · 2026-10-04
Durum: Lag özniteliklerinde ardışıklık ve PTS_L2 tanımı; takım değişimi ölçütü.
Karar: (1) Lag'ler `groupby.shift` yerine (PLAYER_ID, SEZON_YIL−k) anahtarıyla birleştirilir: PTS_L1 yalnızca t−1 sezonundan, PTS_L2 yalnızca t−2 sezonundan gelir (t−1 eksik olsa bile t−2 varsa kullanılır; Marcel mantığıyla tutarlı). (2) TAKIM_DEGISTI, varsa `TEAM_ID` ile karşılaştırılır (SEA→OKC, NJN→BKN gibi taşınmalar değişim sayılmaz), t−1 sezonu yoksa NaN. (3) `oznitelikler.csv` filtrelenmemiş tüm satırları içerir; GP/MIN ve hedef filtreleri `bolme`'de uygulanır. (4) Sızıntı testine ek olarak birden fazla kesme yılında aynı kontrol eklendi; sızdıran bir sütunun (`shift(-1)`) testi kırdığı geçici mutasyonla doğrulandı.
Gerekçe: İskelet §4 ardışık sezon kontrolü; birleştirme tabanlı lag sezon boşluklarında yanlış değer üretemez.

## K-012 · Faz 4 · 2026-10-04
Durum: Bölme filtreleri ve değerlendirme kümesi tanımı.
Karar: Tüm kümelerde t sezonunda GP ≥ 20 ve MIN ≥ 10; eğitim/doğrulama/test'te ek olarak HEDEF_PTS dolu ve t+1 sezonunda GP ≥ 20 (`HEDEF_GP`, yalnız filtre — öznitelik değil). t+1'de dakika filtresi uygulanmadı. Tahmin kümesi: 2025 sezonu, GP ≥ 20 ve MIN ≥ 10 (406 oyuncu).
Gerekçe: CLAUDE.md §3.7 (t+1'de en az 20 maç) ve Faz 6 tanımı; config değerleri değiştirilmedi. Boyutlar: eğitim 6066, doğrulama 1009, test 665, tahmin 406.

## K-013 · Faz 4 · 2026-10-04
Durum: Model ayrıntıları (eksik değer, sınırlar, erken durdurma, seçim).
Karar: Ridge/RF: sklearn Pipeline (medyan doldurma + eksiklik göstergesi, Ridge'de StandardScaler; yalnız eğitimde fit). LightGBM: NaN doğal, `deterministic=True`, erken durdurma doğrulama kümesinde l1 metriği (100 tur); bulunan en iyi iterasyon parametre olarak kaydedilir. Tüm tahminler `SinirliModel` sarmalayıcısında [0, 40] aralığına kırpılır (`config.sinirlar`, CLAUDE.md §3.8). Seçim doğrulama MAE'siyle; fark < 0,02 ise sadelik sırası Ridge > RF > LightGBM.
Gerekçe: İskelet §8. Not: LightGBM'in erken durdurması doğrulama kümesini kullandığından doğrulama MAE'si LightGBM lehine hafif iyimserdir; buna rağmen Ridge eşitlik kuralıyla seçildi.
Sonuç: Doğrulama MAE — naif 2,381 · Marcel 2,471 · Ridge(α=0,1) 2,244 · RF 2,270 · LightGBM 2,233. Seçilen: Ridge (LightGBM'den farkı 0,011 < 0,02).

## K-014 · Faz 4 · 2026-10-04
Durum: `test_model::test_ayni_seed_ile_deterministik` aralıklı başarısız (MAE'ler ~4e-16 farklı).
Karar: Kök neden: RandomForest `n_jobs=-1` ile tahminde ağaç çıktıları iş parçacıklarında farklı sırayla toplanıyor. Eğitim paralel bırakıldı, eğitimden sonra tahminci `n_jobs=1`'e alındı (`_rf_tahmini_sabitle`). Test gevşetilmedi; 6 tekrarlı izole denemede fark kalmadı.
Gerekçe: Test seti bayrağı model kimliğine bağlı; bit düzeyinde determinizm yeniden üretimi güvenceye alır.

## K-015 · Faz 4 · 2026-10-04
Durum: Test değerlendirmesinde hangi model örneği kullanılacak; Marcel neden naiften kötü?
Karar: Test, doğrulamada seçilen ve yalnız eğitim kümesinde eğitilmiş modelle (yeniden eğitim yapmadan) bir kez yapıldı; model seçimi test öncesi commit edildi (2fd599b). Marcel spesifikasyona (ağırlıklı ort. + eğitimden yaş eğrisi) sadık uygulandı; ortalamaya dönüş için lig ortalamasına çekme bileşeni İskelet'te olmadığından eklenmedi.
Gerekçe: Doğrulanan model = test edilen model. Bulgu: 5-4-3 ağırlıklı ortalama, yükselen oyuncuların son sezonunu geride bırakıyor ve yaş düzeltmesi PTS deltasından hesaplandığı için ağırlıklı ortalamaya uygulandığında eksik kalıyor; bu yüzden Marcel doğrulamada naiften kötü (2,471 > 2,381). Testte ikisi neredeyse eşit (2,565 / 2,568).
Sonuç (test, tek sefer): Ridge 2,402 · naif 2,568 · Marcel 2,565.

## K-016 · Faz 5 · 2026-10-04
Durum: Hata analizi hangi kümede; kısa sezonlar doğrulamada yok; SHAP yöntemi.
Karar: (1) Hata analizi ve SHAP doğrulama kümesinde; test kümesi Faz 4 sonrası hiç kullanılmadı (yalnız `metrikler.json`'daki test MAE'si raporda anılır). (2) Kısa sezonlar (2011, 2019, 2020 → `config.kisa_sezonlar`) için seçilen yapılandırma 2005-2022'de ileriye dönük yeniden eğitildi (y yılı için yalnız ≤ y−1 satırları; test yılları dışarıda). (3) Ridge için SHAP analitik ve kesin hesaplanır: w·(z − E[z]) (bağımsız maskeleyici, eksiklik göstergeleri özgün özniteliğe eklenir; toplamsallık hatası 1e-14). Permütasyon açıklayıcısı 5,5 dk sürüyordu; ağaç modeller için TreeExplainer, diğerleri için permütasyon yedek yol olarak kaldı. (4) Yaş kısmi bağımlılığında AGE_KARE = AGE² tutarlı değiştirilir; "kısmi etki" = ortalama tahmin − ortalama PTS(t) (yaşa göre beklenen değişim), EDA delta eğrisiyle (yalnız eğitim yılları) karşılaştırılır. (5) En büyük hataların açıklamaları t+1 dakika/takım/GP bilgisini yalnızca açıklama için kullanır (öznitelik değil).
Sonuç: Makullük ✅ (tahmin 1,43-33,29; ort. tahmin 11,74 / gerçek 11,25; ≤23 yaş pozitif, 31+ negatif). Sistematik yanlılık +0,49 raporlandı.

## K-017 · Faz 6 · 2026-10-04
Durum: Final model, aralık ve tahmin tablosu ayrıntıları.
Karar: Seçilen tür ve parametreler (Ridge α=0,1) eğitim + doğrulama + test (7.740 satır) ile yeniden eğitildi (`models/final_model.joblib`; test değerlendirmesinde kullanılan yalnız-eğitim modeli `en_iyi_model.joblib` ayrı tutuldu). %80 aralık: LightGBM quantile α=0,1/0,9, parametreler doğrulamadaki en iyi LightGBM'den (num_leaves 15, lr 0,03, 232 iterasyon). Aralık zorla tahmini kapsayacak şekilde kırpılmadı; alt ≤ tahmin ≤ üst oranı 0,998 (DoD ≥ 0,95). Kalibrasyon: yalnız eğitimde eğitilen quantile modelleri doğrulamada %78,7 kapsama (hedef %80). Tahmin tablosu sütunları: PLAYER_ID, OYUNCU, TAKIM, YAS_2025_26, PTS_2025_26, TAHMIN, ALT, UST.
Gerekçe: CLAUDE.md Faz 6; test verisini eğitime katmak değerlendirme değildir (test metrikleri Faz 4'te bir kez alınmıştı).

## K-018 · Faz 6 · 2026-10-04
Durum: "Temiz durumdan make hepsi" tanımı ve test seti bayrağı; README sayılarının tutarlılığı.
Karar: Temiz durum = `data/raw/` ve `reports/test_kullanildi.flag` hariç tüm üretilen dosyalar (data/processed, models, reports/*.md/json/csv, figures) silinmiş hal. Bayrak bir koruma kaydıdır, çıktı değil; silinmesi korumayı anlamsızlaştırırdı. Temiz çalıştırmada `test-degerlendir` aynı modeli bulup "yeniden üretim" yaptı ve tüm çıktılar commit edilmiş sürümlerle bayt düzeyinde aynı çıktı (`git status` boş). README elle yazıldı; `tests/test_rapor.py` README'deki doğrulama/test MAE'lerinin ve ilk 20 tahminin `reports/` dosyalarıyla birebir eşleştiğini doğrular. Gerçek "temiz klon" testi proje klasörü dışında dosya oluşturmayı gerektirdiğinden (İskelet §7.6) yapılmadı; `make kur` Faz 0'da doğrulandı.
Gerekçe: Agent.md §6 Faz 6 kapısı, §10.7 ve İskelet §7.5-7.6.

## K-019 · Faz 6 · 2026-10-04
Durum: Geçici deneme betikleri nereye yazıldı?
Karar: Kök neden izolasyonu için küçük betikler (RF determinizmi, SHAP toplamsallığı) ve log çıktıları yalnızca oturuma özel geçici scratchpad dizinine yazıldı; proje verisi veya proje dosyası proje klasörü dışında oluşturulmadı/değiştirilmedi.
Gerekçe: Proje klasörünü geçici dosyalarla kirletmemek; şeffaflık için kayda geçirildi.

## K-020 · Faz 6 (ek) · 2026-10-04
Durum: Kullanıcı 2026-27 tahminlerinin PDF olarak sunulmasını istedi.
Karar: `src/pdf_rapor.py` + `make pdf` hedefi (`hepsi` zincirinin sonuna eklendi) → `reports/tahmin_2026_27.pdf`. Sayfa 1: özet, model karşılaştırması (doğrulama/test MAE), ilk 20 oyuncunun %80 aralık grafiği; sonraki 10 sayfa: 406 oyuncunun tamamı tahmine göre sıralı tablo. PDF yalnızca mevcut `reports/` çıktılarını okur; model veya test setiyle yeni bir işlem yapılmaz. `test_rapor.py` dosya listesine eklendi.
Gerekçe: Yeni paket gerekmesin diye matplotlib `PdfPages` kullanıldı (requirements.txt değişmedi). `CreationDate` yazılmıyor; aynı girdiden bayt düzeyinde aynı PDF üretiliyor (iki çalıştırmada md5 aynı), böylece temiz `make hepsi` tekrar üretilebilirliği korunuyor.
Alternatifler: reportlab (reddedildi: yeni bağımlılık gerektirirdi).

## K-021 · Faz 6 (ek) · 2026-10-04
Durum: Kullanıcı tahminleri ve yöntemi anlatan bir web sitesi istedi; takımların güncel olmasını istedi (örnek: LeBron James 2025-26'da LAL, 2026-27 kadrosunda PHI).
Karar: (1) `src/kadro.py` + `make kadro`: nba_api `PlayerIndex` (sezon `config.kadro.sezon` = 2026-27) ile günlük tarihli kadro görüntüsü `data/raw/kadro_2026-27_YYYY-AA-GG.csv`; aynı gün API'ye tekrar gidilmez, eski görüntüler silinmez. 4 Ekim 2026 görüntüsünde tahmin listesindeki 406 oyuncudan 273'ü aynı takımda, 103'ü takım değiştirmiş, 30'u hiçbir kadroda değil. (2) Güncel takım **yalnızca gösterimde** kullanılır (site ve PDF); model, öznitelikler ve tahmin CSV'si değişmedi. t+1 takımını öznitelik yapmak sızıntı olurdu (İskelet §4, CLAUDE.md §1 altın kural); bu yüzden takım değiştiren oyuncuların tahmini yeni takımdaki rolü yansıtmaz ve sitede bu açıkça yazılır. (3) `src/web_sitesi.py` + `site/sablon.html` + `make site` → `site/index.html` (çevrimdışı, `hepsi` zincirinde). Sayfadaki sayılar `reports/`, işlenmiş veri ve kadro görüntüsünden otomatik doldurulur. (4) Sitede "verilerin güncelliği" bölümü: istatistik sezonu, kadro tarihi, değişen/kadrosuz oyuncu sayısı.
Gerekçe: Tek veri kaynağı kuralı (İskelet §7.3) korunur: kadro da nba_api'den. `kadro` hedefi ağ gerektirdiği için `hepsi`'ye eklenmedi; `site` mevcut en yeni görüntüyü kullanır, görüntü yoksa 2025-26 takımlarıyla ve uyarıyla üretilir.
Alternatifler: Takım değişikliğini modele katmak (reddedildi: kapsam dışı ve sızıntı riski; README "Gelecek Çalışmalar"a uygun).

## K-022 · Faz 6 (ek) · 2026-10-04
Durum: Kullanıcı, sitede en büyük hataların yanında verilerle uyuşan (isabetli) tahmin örneklerinin de "Doğru tahminler" bölümünde gösterilmesini istedi.
Karar: `src/yorumla.py` → `en_isabetli_tahminler`: doğrulama kümesinde (2020-22) naif tahminin en az 3 sayı yanıldığı, yani sayısı gerçekten değişen 315 oyuncu-sezon arasından model hatası en küçük 10 satır; `isabet_aciklamasi` yalnızca t ve öncesi bilgiden (yaş, PTS_AGIRLIKLI, GP) neden yazar. Tablo `hata_analizi.md`'ye, özet (`isabet_dogrulama`: değişen 315, 1 sayı altı 12, naifi yenme %72,1, genel 1 sayı altı %28,7) `metrikler.json`'a yazılır; site bunları okur.
Gerekçe: En küçük hatayı tüm oyunculardan seçmek PTS'si hiç değişmeyen yedek oyuncuları getirir ve naif tahminin de isabet ettiği durumları "başarı" gibi gösterirdi. Seçilmiş örneklerin yanıltmaması için sitede genel MAE ve oranlar birlikte verilir. Test kümesi kullanılmadı (İskelet §7.5).

## K-023 · Faz 6 (ek) · 2026-10-04
Durum: Kullanıcı "Doğru tahminler" bölümünün PDF'e de eklenmesini istedi.
Karar: `src/pdf_rapor.py` → `isabet_sayfasi`: özet sayfasından sonra (sayfa 2) en isabetli 10 doğrulama tahmini tablosu + dört genel oran (naifi yenme %72,1, 1 sayı altı 12/315, genel %28,7, MAE 2,24) ve "seçilmiş örnekler" uyarısı. Veri K-022'deki kaynaklardan (`hata_analizi.md`, `metrikler.json`) okunur; tablo ayrıştırma `src/web_sitesi.py`'deki `md_tablo`/`aciklama_sadelestir` ile ortak. PDF 11 → 12 sayfa; bayt düzeyinde deterministik kaldı.

## K-024 · Faz 6 (ek) · 2026-10-04
Durum: Kullanıcı siteyi GitHub + Vercel ile yayına almak istedi; Vercel `requirements.txt` yüzünden projeyi Python uygulaması sanıp "No python entrypoint found" hatası verdi.
Karar: Kök dizine `vercel.json` eklendi: framework yok, kurulum ve derleme komutu boş, çıktı dizini `site`. Vercel yalnızca önceden üretilmiş `site/index.html`'i statik olarak sunar; Python pipeline'ı Vercel'de çalışmaz (veri ve model yerelde `make site` ile üretilip commit'lenir).
Gerekçe: Yayınlama kullanıcının kararı ve eylemi (İskelet §7.2'de ajan için kapsam dışı); ajan yalnızca yapılandırma dosyasını hazırladı, push ve Vercel bağlantısı kullanıcıda.

## K-025 · Üçlük devrimi Görev 6 · 2026-11-28
Durum: `make notebook` (`$(PY) -m jupyter nbconvert`) PATH'teki sistem Python 3.13'ün `jupyter-nbconvert`'ünü çağırdı; çekirdek venv dışı Python'da açıldı ve `lightgbm` bulunamadı.
Karar: Makefile `notebook` hedefi `$(PY) -m nbconvert ...` olarak değiştirildi (nbconvert ve çekirdek doğrudan venv Python'unda çalışır).
Gerekçe: `jupyter` başlatıcısı alt komutu PATH'te arar; `-m nbconvert` PATH'ten bağımsızdır, tekrar üretilebilirlik artar.
Alternatifler: kernelspec'i mutlak yola sabitlemek (yalnız yerel .venv'i düzeltir, temiz klonda tekrar eder; reddedildi).

## K-026 · Üçlük devrimi · 2026-11-22
Durum: Proje gelecek sezon sayı ortalaması (PPG) tahmini yapıyordu; kullanıcı amacı değiştirmek istedi.
Karar: Kullanıcı kararıyla PPG tahmini tamamen kaldırıldı. Yeni soru: 2000-01 → 2025-26 arasında artan üçlük sayısı oyunun verimliliğini, ligin yapısını ve oyunun matematiğini lig geneli ve oyuncular üzerinden nasıl değiştirdi? Yaklaşım: lig matematiği + KMeans oyuncu tipleri + açıklayıcı LightGBM/SHAP + küçük bir karşı-olgusal bölüm; ML bir notebook'ta, bulgular statik sitede. Eski modüller, testler, raporlar ve `models/` silindi (Görev 1); `data/raw/` önbelleği ve `veri_topla.py` korundu. Ana tablo `data/processed/birlesik_ham.csv` (hedef sütunu yok).
Gerekçe: Kullanıcının kararı (spec `docs/superpowers/specs/2026-11-22-ucluk-devrimi-design.md` §5). Git geçmişi eski hâli saklar.
Alternatifler: Gelecek sezon üçlük denemesi tahmini (reddedildi: "nasıl etkiledi" sorusunu cevaplamaz).

## K-027 · Üçlük devrimi Görev 5 · 2026-11-28
Durum: Spec'in ilk hâli ikinci model hedefi olarak hücum reytingini (`OFF_RATING`) öneriyordu.
Karar: `OFF_RATING` hedeften çıkarıldı; ikinci hedef 2'lik isabet yüzdesi (`FG2_PCT`). `OFF_RATING`, `DEF_RATING`, `PACE`, `PIE` tabloda durur, analizde kullanılmaz.
Gerekçe: Advanced tablosundaki `OFF_RATING` oyuncunun kendi verimi değil, o sahadayken takımının 100 hücumda attığı sayıdır; oyuncu verimi modelinin hedefi olamaz. `FG2_PCT`'nin üçlükle mekanik bağı yoktur, bu yüzden TS%'nin üçlüğü tanım gereği ödüllendirmesini dengeler.

## K-028 · Üçlük devrimi Görev 2 · 2026-11-28
Durum: Lig oranları ("takım başına maç başı üçlük" vb.) için payda; veride takım maç sayısı yok.
Karar: Payda hücum: `HUCUM = FGA − OREB + TOV + 0,44 × FTA`, oyuncu toplamlarından (Σ maç başı × GP). Tüm lig oranları (FG3A_100, PTS_100) bu toplamlardan türetilir; elle yazılmış maç veya takım sayısı yok. Tempo (maç başı hücum) gösterilmez. Katsayı `config.yaml` `lig.hucum_fta_katsayi`.
Gerekçe: Takım sayısını (29/30) ve sezon maç sayısını (kısa sezonlar dahil) elle yazmak hem sabit gömmek hem hata kaynağı olurdu. Hücum tahmini standart ama yaklaşık bir formüldür; sitede ve README'de sınır olarak belirtildi.

## K-029 · Üçlük devrimi Görev 5 · 2026-11-28
Durum: Hangi model yorumlanacak; SHAP/kısmi bağımlılık hangi eğitim verisiyle yapılacak?
Karar: Yorumlama modeli sabit olarak LightGBM; Ridge ve eğitim ortalaması yalnızca kıyas (baseline). Hiperparametreler ve erken durdurma doğrulamayla seçilir, test bir kez bu ayarlarla kullanılır. Ardından SHAP, PAR3 kısmi bağımlılığı ve karşı-olgusal için LightGBM aynı ayarlarla (`n_estimators = best_iteration`) 2000-2025'in tamamında yeniden eğitilir.
Gerekçe: Soru açıklayıcıdır, en iyi tahminciyi seçmek değil; modeli sonuca göre değiştirmek seçim yanlılığı yaratırdı. Sezon yılı en büyük SHAP payına sahip ve ağaçlar eğitim yıllarının dışına ekstrapolasyon yapamaz; yalnız ≤ 2019'la eğitilmiş model 2020 sonrasını 2019 gibi görürdü.
Sonuç: Doğrulamada LightGBM < Ridge < ortalama (TS% MAE 0,0353 / 0,0388 / 0,0536; 2P% 0,0476 / 0,0525 / 0,0731). Testte MAE'de Ridge biraz önde, RMSE ve R²'de LightGBM önde; notebook, site ve README bunu açıkça yazar.

## K-030 · Üçlük devrimi Görev 7 · 2026-11-28
Durum: Spec §6.3 notebook grafiklerinin PNG olarak `site/figures/`'a kopyalanmasını öngörüyordu.
Karar: Site grafikleri `reports/` verisinden JSON olarak sayfaya gömülür ve tarayıcıda SVG olarak çizilir; PNG'ler yalnızca notebook ve README içindir.
Gerekçe: Mevcut site açık/koyu temayı destekliyordu; PNG'ler koyu temada okunmaz ve sayfayı ağırlaştırır. Sayılar tek kaynaktan (reports/) gelmeye devam eder.

## K-031 · Üçlük devrimi Görev 4 · 2026-11-28
Durum: Silüet skoru k = 4'ü seçti (4-8 aralığının alt sınırı, skor 0,234); beklenen "üçlük atan uzun" kümesi çıkmadı.
Karar: k = 4 kabul edildi; adlandırma kuralı belirli bir tipi üretmek için zorlanmadı. Tipler: Klasik uzun, 3-and-D / spot-up, Rol oyuncusu, Top taşıyan yaratıcı. Notebook, site ve README kümelerin betimsel olduğunu ve ayrı bir "üçlük atan uzun" tipi olmadığını yazar.
Gerekçe: Aralık ve öznitelikler spec'te sabitti; sonucu beklentiye göre ayarlamak (k'yi elle seçmek, öznitelik değiştirmek) veriye uydurma olurdu. Düşük silüet, profillerin ayrık gruplardan çok sürekli bir yelpaze olduğunu gösterir; bu da bir bulgudur.

## K-032 · Üçlük devrimi Görev 6 · 2026-11-28
Durum: Notebook'taki `src` logger'ları INFO düzeyinde dosya yazarken mutlak yerel yolu (`C:\Users\...`) basıyordu; notebook çıktılarıyla birlikte GitHub'a gidiyor.
Karar: Notebook'ta `src` logger'ları WARNING düzeyine alındı. Commit edilen notebook çıktılarında ve diğer dosyalarda yerel mutlak yol olmaması Agent.md K9 kapısının parçası yapıldı.
Gerekçe: Gizlilik (İskelet §7.6); INFO satırları okura bilgi katmıyordu. Uyarılar (ör. sızıntı alarmı) görünür kalır.

## K-033 · Üçlük devrimi Görev 5 · 2026-11-28
Durum: Görev 5 geliştirmesi sırasında `verim_calistir` gerçek veride, resmi notebook çalıştırmasından önce bir kez geçici bir dizinde çalıştırıldı; bu çalıştırma test metriklerini de hesapladı.
Karar: Dürüstlük için kayda geçirildi. Bu çalıştırmadan sonra hiçbir model, öznitelik, ızgara veya parametre değişikliği yapılmadı; resmi çalıştırma aynı ayarları (TS%: num_leaves 31, lr 0,1, 102 iterasyon; 2P%: num_leaves 15, lr 0,03, 397 iterasyon) seçti ve bayrağa yazdı. Test sonuçları (LightGBM'in testte Ridge'i MAE'de yenememesi dahil) olduğu gibi raporlandı.
Gerekçe: İskelet §7.5 "test sonucuna bakıp geri dönülmez" kuralı korundu; ancak test metriklerinin resmi çalıştırmadan önce bir kez görüldüğü gizlenmemeli.

## K-034 · Üçlük devrimi Görev 8 · 2026-11-28
Durum: Son doğrulamada "temiz durum" tanımı; K-018 test bayrağını silmiyordu.
Karar: Temiz durum = `reports/` (figures ve `test_kullanildi.flag` dahil), `site/index.html` ve `data/processed/` silinmiş hal; `data/raw/` asla silinmez. Bayrak aynı veri, aynı ızgara ve `random_state = 42` ile deterministik olarak yeniden yazılır; bu çalıştırmada içeriğinin commit edilmiş sürümle aynı çıkması, hiçbir ayarın değişmediğinin kanıtıdır. Bayrağı silip farklı ayarla test değerlendirmesi yapmak yine yasaktır (İskelet §7.5). Ardından `make hepsi`, `make test-tam`, `make lint` çalıştırıldı.
Sonuç: `make hepsi` exit 0 (56 sn); `reports/` (PNG'ler ve bayrak dahil) ve `site/index.html` commit edilmiş sürümle bayt düzeyinde aynı; notebook'ta yalnızca hücre çalıştırma zaman damgaları değişti. `make test-tam` 71 passed, `make lint` temiz.

## K-035 · Üçlük devrimi son inceleme · 2026-11-28
Durum: `test_degerlendir`, bayraktaki kaydı `best_iteration` dahil tüm parametre sözlüğüyle karşılaştırıyordu. LightGBM'in erken durdurması başka bir makinede (farklı CPU/iş parçacığı, kayan nokta sırası) birkaç tur farklı durabilir; bu durumda temiz bir klonda `make notebook` ayarlar değişmediği hâlde RuntimeError verirdi.
Karar: Karşılaştırma yalnızca ayarlanan düğmelerle (`num_leaves`, `learning_rate`) yapılır (`KARSILASTIRILAN_AYARLAR`). `best_iteration` bayrağa bilgi amaçlı yazılmaya devam eder ama karşılaştırılmaz; mevcut bayrak dosyası yeniden yazılmadı. README "aynı makinede bayt düzeyinde aynı" olarak yumuşatıldı ve başka makinede sayıların son basamaklarda farklılaşabileceği eklendi. Testler: aynı düğmeler + farklı `best_iteration` geçer ve bayrağı değiştirmez; farklı `num_leaves` RuntimeError verir.
Gerekçe: Test seti koruması "test seti farklı bir ayarla kullanılmasın" amacını taşır; ayar, ızgaradan seçilen düğmelerdir. `best_iteration` aynı ayarın doğrulama setindeki erken durdurma sonucudur ve test setine bakılarak seçilmez; onu karşılaştırmak korumayı güçlendirmeden yeniden üretilebilirliği kırar.
Alternatifler: `best_iteration` için tolerans (reddedildi: keyfi eşik); bayrağı makine başına yazmak (reddedildi: korumayı anlamsızlaştırır).

## K-036 · Şut haritası · 2026-11-28
Durum: Kullanıcı, sahada boyalı alan, orta mesafe ve üçlük bölgelerini gösteren, yıl ve dönem bazlı ısı haritaları istedi. CLAUDE.md §3.5 ve İskelet §7.2 şut konumunu ve şut haritalarını kapsam dışı sayıyordu, çünkü `LeagueDashPlayerStats` yalnızca 2'lik / 3'lük ayrımı verir.
Karar: Kapsam kullanıcı kararıyla genişletildi. Kaynak `nba_api` `LeagueDashTeamShotLocations` (By Zone, Totals, normal sezon): 26 sezonun takım × bölge toplamları `data/raw/Bolge_{yil}.csv` olarak önbelleğe alındı, `make veri` `data/processed/bolge_ham.csv` yazar. Takımlar toplanarak lig geneli elde edilir. Haritada beş bölge var: pota altı, boyalı alan, orta mesafe, köşe üçlük (sol + sağ) ve kavis üçlük. API'nin "Corner 3" sütunu sol + sağ toplamı olduğu için alınmadı (çift sayım). Yarı saha gerisi şutları haritaya girmez (binde birkaç). Dönemler `oyuncu.donem_uzunluk` (5 yıl), oranlar dönem toplamlarından hesaplanır. Renk ölçeği basamaklıdır (5 basamak, `saha.renk_esikleri`) ve tüm dönem ve sezonlarda aynıdır. Notebook'ta bölüm 3.1 vardır; sitede 03 · Saha bölümü vardır: ölçü (pay / isabet / şut başına sayı), dönem düğmeleri ve tek sezon kaydırıcısı.
Doğrulama: Bölge toplamları oyuncu verisinin lig FGA ve FG3A toplamına her sezonda %2 içinde (`test_veri.py`); en büyük fark üçlüklerde ~%1,5'tir (bazı üçlükler geri sahaya düşer).
Sınır: Bölge iddiaları yalnızca lig geneli içindir; oyuncu bazında bölge, tek tek şut koordinatı ve bölge içi dağılım yoktur. Oyuncu analizleri ve model değişmedi; model sonuçları ve test bayrağı etkilenmedi. 2P% artışının bileşimden mi bölge içi isabetten mi geldiği ayrıştırılmadı. Sitedeki sabit cümleler `saha_anlati_kontrol` ile denetlenir: orta mesafe en çok pay kaybeden bölge, pota altı payı ±3 puan içinde, son dönemde orta mesafe şut başına en az getiren bölge.
Alternatifler: `ShotChartDetail` ile şut koordinatları (reddedildi: sezon başına ~200 bin şut ve takım/oyuncu başına istek, önbellek ve süre maliyeti yüksek; hikâye için bölge düzeyi yeterli). Oyuncu bazında bölge (`LeagueDashPlayerShotLocations`, reddedildi: model ve tipler bu değişiklikle değişmesin diye kapsam dışı bırakıldı).

## K-037 · Oyuncu şut haritaları · 2026-12-01
Durum: Kullanıcı, lig geneli bölge haritasına ek olarak oyuncuların şutlarını nereden kullandığının nokta şeklinde gösterilmesini istedi; oyuncular "en popüler ve en çok üçlük kullananlar" olacaktı. K-036 oyuncu bazında bölgeyi ve şut koordinatını kapsam dışı bırakmıştı.
Karar: Kapsam kullanıcı kararıyla genişletildi. Oyuncular veriden seçilir: 2000-01 → 2025-26 toplam üçlük denemesine (Σ maç başı FG3A × GP) göre ilk 12 (`oyuncu_harita.oyuncu_sayisi`). "Popülerlik" veride ölçülemediği için seçim ölçütü yalnızca hacimdir. Her oyuncunun veride oynadığı her sezonun normal sezon şutları `ShotChartDetail` ile `data/raw/sut/{id}_{yil}.csv` olarak önbelleğe alındı (209 oyuncu-sezon); `make veri` `data/processed/oyuncu_sut.csv` yazar. Koordinatlar pota merkezli feet × 10'dur (X = 25 + LOC_X/10, Y = 5,25 + LOC_Y/10); bölge API'nin `SHOT_ZONE_BASIC` alanından gelir. Sitede sayfa boyutu için oyuncu-dönem başına en çok 700 şutluk (`ornek_sut`) `random_state = 42` örnek çizilir; "Tümü" için tüm şutlardan ayrı örnek alınır (dönem örneklerini birleştirmek kısa dönemleri fazla temsil ederdi). Tablolardaki paylar ve isabetler tüm şutlardan hesaplanır. İlk/son dönem kıyası yalnızca en az 300 şutlu (`min_donem_sut`) dönemlerle yapılır; ilk denemede Kyle Lowry'nin 25 şutluk 2025 dönemi "orta mesafe %0" gösteriyordu.
Doğrulama: Her oyuncu-sezonun şut kaydı sayısı oyuncu istatistiğindeki FGA × GP'ye %3 içinde (`test_veri.py`). Sitedeki "oyuncuların çoğunda orta mesafe payı düştü" cümlesi `saha_anlati_kontrol` ile denetlenir.
Sınır: 12 oyuncu üçlüğe en yatkın oyunculardır, ligi temsil etmez; 2000-01 öncesi kariyer yılları veride yok. Oyuncu tipleri, hacim analizi ve model değişmedi; test bayrağı etkilenmedi.
Alternatifler: Tüm oyuncuların şut kaydı (reddedildi: binlerce oyuncu-sezon isteği ve büyük veri; hikâye için gerekmiyor). Dönem liderleri (dönem başına 5 oyuncu, ~30 kişi; reddedildi: kısa dönem görünürlüğü olan oyuncular için düşük şut sayısı ve daha uzun indirme).

## K-038 · Site hareket ve görsel iyileştirme · 2026-12-01
Durum: Kullanıcı sitenin görsel tarafının "Tailwind CSS tarzı" animasyonlarla geliştirilmesini istedi. Site tek bir statik HTML dosyasıdır; derleme adımı yoktur ve Python hattıyla üretilir.
Karar: Tailwind kütüphanesi eklenmedi; Tailwind'in hareket dili (ease-out / ease-in-out eğrileri, 150/300/500/700 ms süreler, `fade-in-up`, `ping`, `shadow-sm/md/lg`, `hover:-translate-y-1`, `transition-colors`) düz CSS olarak `site/sablon.html` içine yazıldı. Eklenenler: açılışta sıralı fade-in-up, başlıkta gradyan parıltı ve sayaç animasyonu (son metin sayfadaki değerle birebir aynı); kaydırınca beliren kutular (IntersectionObserver); çizgi grafiklerin soldan sağa çizilmesi, 3PAr son noktasında nabız; SHAP çubuklarının büyümesi; yığılmış alanların sırayla belirmesi; ısı haritasında ölçü/dönem değişince renk geçişi; oyuncu noktalarının sıralı belirmesi; menüde etkin bölüm alt çizgisi; sayfa üstünde kaydırma ilerleme çubuğu; kart, tablo satırı ve düğme hover/active durumları.
Gerekçe: Tailwind'in CDN betiği üretim için önerilmez; derlenmiş Tailwind için Node araç zinciri gerekir ve `make hepsi` hattına ikinci bir ekosistem ekler. Mevcut CSS değişkenleri (açık/koyu tema) korunur. Animasyonlar yalnızca betik `<html>`'e `.hareket` sınıfını ekleyince çalışır: betik yoksa, IntersectionObserver yoksa ya da kullanıcı `prefers-reduced-motion: reduce` istiyorsa içerik doğrudan ve hareketsiz görünür; yazdırmada gizli öğe kalmaz. Grafikler pencere boyutu değişince yeniden çizildiğinde animasyon tekrar oynamaz (`.bitti`).
Doğrulama: Masaüstü (koyu tema) ve 375 px'te yatay taşma yok, konsol hatası yok; sayaçlar sayfadaki değerlerle bitiyor; `make test-tam` 92 passed; `make lint` temiz.
Alternatifler: Tailwind Play CDN (reddedildi: üretim için değil, çalışma zamanında CSS üretir); Tailwind CLI ile derleme (reddedildi: Node bağımlılığı); animasyon kütüphanesi (GSAP vb., reddedildi: gereksiz bağımlılık).

## K-039 · 30 oyuncu, modern tasarım, isteğe bağlı nokta yükleme · 2026-12-01
Durum: Kullanıcı şut haritalarındaki oyuncu sayısının artırılmasını, animasyonların her bölüme yayılmasını ve görsel stilin modernleştirilmesini istedi.
Karar (oyuncular): `oyuncu_harita.oyuncu_sayisi` 12'den 30'a çıkarıldı; seçim kuralı aynı (Σ FG3A × GP). Yeni oyuncuların sezonları `ShotChartDetail` ile önbelleğe eklendi. İndirme bir kez ağ hatasıyla (DNS) kesildi; önbellek sayesinde yeniden çalıştırma yalnızca eksik sezonları çekti. Notebook metni ve grafik ızgarası oyuncu sayısından bağımsız yazıldı (sayı koddan gelir).
Karar (veri boyutu): Birleşik `data/processed/oyuncu_sut.csv` (~37 MB) artık git'te izlenmez (`.gitignore`); `make veri` onu `data/raw/sut/` önbelleğinden yeniden üretir. Ham önbellek izlenmeye devam eder (İskelet §7.3).
Karar (site): Oyuncu nokta örnekleri sayfaya gömülmez; `site/oyuncular/<PLAYER_ID>.json` dosyalarına yazılır ve oyuncu seçilince `fetch` ile yüklenir. Sayfa boyutu ~537 KB'tan ~130 KB'a indi. Dosya olarak (file://) açılan sayfada noktalar yüklenemez; sayfa bunu açıkça yazar, tablo tüm şutlardan hesaplandığı için yine çalışır. Vercel `site/` klasörünü sunduğu için yayında sorun yoktur.
Karar (tasarım): "Gece maçı, saha planı" kimliği: serin kırık beyaz / gece laciverti zemin, top turuncusu vurgu, saha mavisi ikincil renk, cam kartlar, yüzen hap menü; yazı tipleri Unbounded (başlık), Manrope (metin), JetBrains Mono (veri). İmza öğesi: açılıştaki "göç eden şutlar" sahası. 200 nokta, lig geneli bölge paylarına göre ilk ve son sezon arasında yer değiştirir. Bölge geometrisi `src/saha.py` ile aynıdır; noktanın bölge içindeki yeri temsilidir ve sayfada öyle yazılır. Bölüm etiketlerindeki sıra numaraları kaldırıldı (menü sırayı zaten gösteriyor).
Karar (hareket): K-038'deki düz CSS yaklaşımı genişletildi. Eklenenler: başlıkların maskeyle açılması, metindeki yüzdelerin vurgulanıp sayarak gelmesi, tablo satırları ve lejantların sıralı girişi, tip kartlarında dolan profil ölçerleri, bölümlü kontrollerde yaylı kayan hap, kartlarda imleci izleyen ışık, ortam ışığı, menüde etkin bölümün hapla işaretlenmesi, başa dön düğmesi, yüklenirken nabız. Azaltılmış hareket tercihinde hepsi kapanır; içerik betik olmadan da görünür.
Alternatifler: Tüm oyuncuların şut kaydı (reddedildi: binlerce istek, hikâyeye katkısı orantısız). Noktaları sayfaya gömmeye devam etmek (reddedildi: 30 oyuncuyla sayfa >1,5 MB olurdu). Tailwind derlemesi (K-038'deki gerekçeyle reddedildi).

## K-040 · Lig toplamları resmi takım istatistiklerinden · 2026-12-01
Durum: Kullanıcı sitedeki "Bu veri neyi söyleyemez?" bölümündeki dört sınırın projeye eklenmesini ve çözülmesini istedi. "Lig toplamı yaklaşımı": lig değerleri oyuncu satırlarının toplamıydı ve resmi takım istatistikleriyle karşılaştırılmamıştı (K-028).
Karar: Her franchise'ın tüm normal sezon toplamları `TeamYearByYearStats` ile çekildi (`data/raw/takim/Takim_<TEAM_ID>.csv`, `data/processed/takim_ham.csv`). Lig tablosu (`lig_sezon.csv`) artık takım toplamlarından (`lig.takim_lig_tablosu`); takım maç sayısı bulunduğu için tempo (takım maçı başına hücum) eklendi. Oyuncu toplamı yalnızca karşılaştırma için hesaplanır (`toplam_karsilastirma`): şut ve sayıda fark ≤ %0,20, top kayıplarında oyuncu toplamı her sezon eksik (en çok %5,5; takıma yazılan top kayıpları oyuncu satırında yok), 100 hücumda sayıyı en çok 0,88 yüksek gösteriyordu. Formül hücumu NBA'in resmi hücum sayısıyla (`LeagueDashTeamStats` Advanced POSS) karşılaştırıldı: her sezon %1,3-%1,9 yüksek. Formül korundu, çünkü resmi sayı 1996-97 öncesinde yok ve tarihçe tek ölçü istiyor.
Etki: Lig sayıları sitede ve README'de son basamaklarda değişti (ör. 100 hücumda sayı 2025-26: 113,6 → 112,7). Oyuncu analizleri, tipler, model ve test bayrağı etkilenmedi (`verim_metrikler.json` aynı).
Alternatifler: Resmi POSS'u 2000 sonrası için kullanmak (reddedildi: 1996 öncesiyle kopukluk yaratır). Oyuncu toplamını korumak (reddedildi: top kayıplarındaki sistematik eksik).

## K-041 · Erken dönem: lig tarihçesi 1979-80'den · 2026-12-01
Durum: "Erken dönem yok" sınırı. Oyuncu verisi (nba_api) 1996-97'de başlar; model ve test bölmesi 2000-2025'e göre kuruludur.
Karar: Tarihçe yalnızca lig düzeyinde, takım toplamlarıyla 1979-80'den (`veri.tarihce_baslangic_yil`). API 1979-80 → 1981-82 için FGA ve FG3A'yı 0 verir (isabetler var): bu değerler NaN yapılır; bir sezonda tek takımın denemesi eksikse sezon toplamı yazılmaz. Sayıların üçlükten gelen payı (3 × FG3M / PTS) 1979-80'den, denemeye dayanan ölçüler 1982-83'ten başlar (`lig_tarihce.csv`). Oyuncu analizleri, tipler ve model 2000-01'de kalır: oyuncu verisini geriye uzatmak eğitim setini değiştirir ve test setini ikinci kez kullanmayı gerektirirdi (K8).
Doğrulama: Takım sayıları ligin genişleme tarihçesiyle aynı (22 → 30), takım başına maç ≤ 82 (`test_veri.py`).

## K-042 · Doğal deney: kısa üçlük çizgisi (1994-95 → 1996-97) · 2026-12-01
Durum: "Nedensellik yok" sınırı. Model ve karşı-olgusal ilişkiseldir; nedensel bir soru için gözlemsel veride dışsal bir değişiklik gerekir.
Karar: NBA'in üçlük çizgisini 1994-95'te 22 feet'e indirip 1997-98'de geri alması doğal deney olarak kullanıldı (`src/dogal_deney.py`, `dogal_deney.kisa_cizgi`). Tasarım: iki yönlü (açılma/kapanma) sınama; takım düzeyinde kendi önceki sezonuyla karşılaştırma ve kesin işaret testi; kural değişmeyen sezonlardaki "üçlük payını artıran takım payı" dağılımı plasebo. Bulgular: kısalınca 27/27 takımda arttı (lig %11,7 → %18,8, 43 yıllık değişimin en büyüğü), geri gelince 28/29 takımda düştü (%21,2 → %15,9, en büyük düşüş); plasebo %40-%87 (ortalama %63). Site bu cümleleri `genisleme_anlati_kontrol` ile denetler.
Bölge verisiyle fark-farka (köşe kontrol, kavis tedavi) planlanmıştı; 1996-97 bölge verisi kısa çizgiyi tanımıyor (bölgelerde üçlük payı %10,7, resmi %21,2: 22-23,75 ft üçlükler orta mesafe sayılmış), bu yüzden yapılmadı ve sınır olarak raporlandı (`bolge_ucluk_karsilastirma`).
Dil: Nedensel yorum yalnızca "üçlüğün maliyeti ile ne kadar denendiği" bağı için, sınırlarıyla (1994-95'teki diğer kural değişiklikleri, kontrol ligi yok). Model bölümlerinin dili değişmedi.

## K-043 · Şut konumu: mesafe dilimleri, tüm oyuncular, 2P% ayrıştırması · 2026-12-01
Durum: "Şut bölgeleri kaba ve lig genelidir" sınırı; metin ayrıca K-037'den beri kısmen eskimişti (30 oyuncunun koordinatları var).
Karar: (1) `LeagueDashTeamShotLocations` 5ft Range ile 5 feet'lik dilimler (30 ft ve ötesi birleşik, `mesafe_sezon.csv`). (2) `LeagueDashPlayerShotLocations` ile her oyuncu-sezonun bölge toplamları (`oyuncu_bolge_ham.csv`); filtreli oyuncularda maç başı ≥ 3 orta mesafe deneyen oyuncu sayısı (`oyuncu_bolge.mac_basi_esik`, hacim tablosuyla aynı yuvarlama) ve tip × dönem orta payı. (3) 2P% değişimi bileşim ve bölge içi isabet olarak simetrik iki parçaya ayrıldı (artık terim yok): 2000-01 → 2025-26 +8,9 puanın %35'i bileşim, %65'i bölge içi isabet.
Sınır: Model hâlâ yalnızca 2'lik / 3'lük ayrımını görür; test seti bir kez kullanıldığı için öznitelik eklenmedi.

## K-044 · Oyuncu fotoğrafları ve dosyadan açılan sayfa · 2026-12-01
Durum: Kullanıcı oyuncu fotoğrafları ve "sorunların çözülmesini" istedi. Bilinen sorun: site dosya olarak (file://) açıldığında `fetch` engellendiği için oyuncu noktaları yüklenmiyordu (K-039).
Karar: Fotoğraflar NBA'in portre servisinden bağlantıyla gösterilir (`site.foto_url`), depoya kopyalanmaz (telif). Yüklenemezse baş harfler görünür. Fotoğraflar oyuncu şeridinde (seçim düğmeleri), seçili oyuncu kartında, dönem liderleri tablosunda (`donem_liderleri` artık PLAYER_ID taşır) ve notebook 4.1'de. Noktalar `site/oyuncular/<id>.js` betiğiyle yüklenir (`<script>`; sayfadaki `__oyuncuNokta` çağrılır); fetch kullanılmadığı için sayfa dosyadan açıldığında da çalışır.

## K-045 · Karşı-olgusal 20 oyuncu, lig ve saha bölümlerinde eski sezonlar, oyuncu seçici · 2026-12-01
Durum: Kullanıcı karşı-olgusal oyuncu sayısının artırılmasını, oyuncu seçiminin düzeltilmesini, "Lig nasıl değişti?" ve "Üçlükler hangi şutların yerini aldı?" bölümlerinde eski verilerin gösterilmesini ve görsel/hareket iyileştirmesi istedi.
Karar (karşı-olgusal): Oyuncu sayısı koda gömülü 6 yerine `verim.karsi_oyuncu_sayisi` (20); seçim kuralı aynı (2025-26'da maç başı en çok dakika). Çıktı PLAYER_ID taşır (sitede fotoğraf). Model, ayarlar, test seti ve bayrak değişmedi; karşı-olgusal yalnızca tüm veride yeniden eğitilmiş modeli kullanır. 20 satırın biri 2P%'de küçük pozitif çıktı; "her satırda düşüyor" cümlesi "N satırın M tanesinde" olarak değişti ve `anlati_kontrol` çoğunluğu denetler.
Karar (lig): Lig grafikleri varsayılan olarak 1979-80'den tüm tarihçeyi (takım toplamları) gösterir; "2000-01 →" seçimi ana aralığa döner. Metindeki karşılaştırmalar 2000-01'den kalır. Tarih bölümü tekrar etmesin diye yalnızca uzun dönem şut başına sayı grafiğini tutar.
Karar (saha): Isı haritasına 1997-98 → 1999-00 sezonları ve "1997-1999" dönemi eklendi (`bolge_erken_sezon.csv`). 1996-97 kısa çizgi sezonu bölge verisinde üçlükleri yanlış sınıfladığı için (K-042) gösterilmez. Bölge metinleri ve kontrolleri 2000-01'den kalır; açılıştaki göç animasyonu da ana aralıkta.
Karar (arayüz): Oyuncu seçimi yatay şerit yerine aramalı kart ızgarası (fotoğraf, ad, toplam üçlük, yıllar) ve önceki/sonraki düğmeleri. Grafiklerde yerel `title` ipuçları yerine tek yüzen balon ve dikey imleç; tek serili çizgilerde gradyan dolgu; dönem değişiminde çizgiler yeniden çizilerek gelir.

## K-046 · 2000 öncesi sezonlar tüm grafiklerde, açılışta sezon şeridi, yoğunluk haritası · 2026-12-01
Durum: Kullanıcı, 2000 öncesi verisi olan her grafikte (ısı haritası, şut konumları, "Kim azaldı, kim çoğaldı?", "Üçlük atan oyuncular çoğaldı", "Üçlükler hangi şutların yerini aldı?", "Bir şut kaç sayı getirir?") o sezonların da gösterilmesini, açılış görselinde geçmiş sezonların şut yoğunluğunu ve daha sade, bol animasyonlu, anlaşılır bir tasarım istedi.
Karar (veri): `LeagueDashPlayerStats` 1996-97'den veri veriyor. `veri.oyuncu_erken_baslangic_yil` (1996) ile 1996-97 → 1999-00 oyuncu-sezonları ayrı bir dosyaya, `birlesik_erken.csv`'ye yazılır; `birlesik_ham.csv`, model, test seti, bayrak ve `tipler.json` değişmez (K8). Mesafe dilimleri geometrik olduğu için 1996-97'den (kısa çizgi dahil) başlar. Bölgeye dayanan her şey (oyuncu bölgeleri, şut koordinatları, ısı haritası, orta mesafe sayımı, açılış) kısa çizginin kapandığı 1997-98'den başlar (K-042). Harita oyuncuları hâlâ yalnızca 2000-01 → 2025-26 üçlük toplamıyla seçilir; bu 30 oyuncudan erken sezonu olanların 1997-98 → 1999-00 şutları eklendi.
Karar (tipler): Erken oyuncu-sezonlar kümelemeye katılmaz. `tipler.tiplere_ata`, eğitimde saklanan ölçekleyici ve KMeans merkezleriyle onları mevcut tiplere atar; eğitim satırları aynı tipe düşer (testli). Yeniden kümeleme tip tanımlarını ve `tipler.json`'u değiştirirdi.
Karar (dönemler): Ana aralıktan önceki sezonlar tek bir erken dönemde toplanır (`saha.donem_etiketi`, ör. "1996-1999"); 5 yıllık dönem sınırları kaymaz.
Karar (metin): Metindeki karşılaştırmalar ve anlatı kontrolleri 2000-01'den kalır; erken sezonlar grafiklerde, notlarda ve zaman çizelgesinde görünür. Kısa çizginin son sezonu 1996-97 hacim ve tip grafiklerinde yer alır; oradaki sıçrama (ör. maç başı en az 5 üçlük deneyen oyuncu sayısı ertesi sezon düşüyor) doğal deneyle uyumlu; hacim grafiğinde bantla işaretli. Tip grafiğinde sonradan atanan sezonlar kesikli bir çizgiyle kümelenen sezonlardan ayrılır.
Karar (site): Açılışta dönem düğmeleri yerine sezon şeridi (çubuk yüksekliği o sezonun üçlük payı) ve oynat/duraklat. Her sezonda yalnızca küçülen bölgelerin fazla noktaları büyüyen bölgelere taşınır (kararlı göç); sayfa açılınca kendiliğinden oynar, kullanıcı dokununca durur, hareket azaltma tercihinde son sezon gösterilir. Tarih bölümü grafik yerine verilerden üretilen duraklı bir zaman çizelgesi (`kilometre_taslari`). Saha bölümünde gruplanmış mesafe çubukları ve kaydırıcı yerine sezon × mesafe yoğunluk haritası; kısa çizgi sütunları çerçeveli. "Bir şut kaç sayı getirir?" grafiği şut denemesinin kayıtlı ilk sezonundan başlar; ikiliğin daha çok getirdiği sezonlar gölgeli. Bölüm başlarında ilk → son sezon gösterge satırları sayaçla gelir.
Gerekçe: CLAUDE.md §3.4-3.5, K-041, K-042. Erken veriler betimsel grafiklerde kullanılabilir; model ve test seti korunur; kısa çizgi bölge sınıflandırmasını bozar.
Alternatifler: Ana aralığı 1996'ya çekmek (model, test seti ve bayrak yeniden üretilirdi; K8 ihlali, reddedildi). Tipleri 1996'dan yeniden kümelemek (tip tanımları değişirdi, reddedildi). 1996-97 bölge verisini göstermek (üçlükleri orta mesafe sayıyor, reddedildi).

## K-047 · Duyarlı görünüm ve kişisel NBA günlüğü (blog) · 2026-12-01
Durum: Kullanıcı görselliğin duyarlı (responsive) olmasını ve yazılarını paylaşacağı, günlük tarzında ayrı bir blog sayfası istedi.
Karar (duyarlılık): 375 ve 768 px'te ölçüldü. Geniş tablolar (dönem liderleri, model metrikleri, karşı-olgusal) 900 px altında karta dönüşür; her hücre sütun başlığını etiket olarak taşır (`kartTablo`). Diğer tablolar telefonda sıkışık dolgu ve kaydırmasız sığar. Yan yana grafikler ve saha + tablo ikilisi tablet dikeyde alt alta; açılış sahası tablette en çok 560 px. 2P% ayrıştırma grafiğinde sütun adları dar ekranda iki satır. Açılıştaki sezon şeridinde çubuklar telefonda ~6 px olduğu için şerit üzerinde parmak kaydırarak sezon seçilir (dikey kaydırma sayfaya kalır). Açılış göstergeleri ve bölüm göstergeleri ekrana göre küçülür.
Karar (günlük): Yazılar `blog/yazilar/*.md` (YAML ön bilgi: baslik, tarih zorunlu; etiketler, ozet, mac, kapak, taslak isteğe bağlı). `src/blog.py` bunları `site/blog/index.html` ve `site/blog/<kısa-ad>.html` olarak üretir; `make site` ikisini birden üretir, `make blog` yalnızca günlüğü. Markdown için `mistune` (nbconvert ile zaten kurulu, artık requirements'ta sabit). Taslaklar yayınlanmaz; `--taslaklar` yalnızca yerel önizleme içindir ve bir rapor testi yayınlanmış klasörde taslak sayfa olmadığını denetler. Bağlantılar göreli (file:// ve Vercel). Tasarım analiz sayfasının renk ve başlık yazı tipini kullanır; okuma için Newsreader; imza öğesi skor tabelası gibi tarih karoları ve sezon çizgisi; etiket süzgeci `#etiket=` bağlantısıyla paylaşılabilir.
Karar (kurallar): Günlük yazıları yazarın kişisel notlarıdır; "her sayı bir rapor dosyasından gelir" ve `anlati_kontrol` analiz sayfası içindir, günlüğe uygulanmaz. Sayfa altındaki not bunu okura söyler.
Gerekçe: Statik site, derleme adımı yok (K-024); yazıların git'te düz metin durması yazmayı ve gözden geçirmeyi kolaylaştırır.
Alternatifler: Harici blog platformu (siteden kopuk, reddedildi); istemci tarafında Markdown çözümleme (dosyadan açılınca fetch engelli, K-044; reddedildi); kendi Markdown ayrıştırıcımız (gereksiz, mistune zaten kurulu).

## K-048 · Diğer NBA projelerine menü bağlantıları · 2026-12-01
Durum: Kullanıcı, fantezi 9-cat oyuncu değeri sitesi ve Alt/Üst tahmin oyunu ile bu projenin birbirine bağlanmasını; menüdeki "Fantezi" sekmesinin oraya yönlendirmesini istedi.
Karar: `config.yaml` `site.fantezi_url` ve `site.alt_ust_url`; şablonda `__FANTEZI_URL__`, `__ALT_UST_URL__` yer tutucuları. Menüde "Fantezi ↗" ve "Alt/Üst ↗" dış bağlantıları, altbilgide "Diğer projeler" satırı. Bağlantılar aynı sekmede açılır (Günlük gibi).
Gerekçe: Sabitler koda gömülmez (CLAUDE.md §5); test, adreslerin sayfada olduğunu denetler.
Alternatifler: Adresleri şablona doğrudan yazmak (config kuralına aykırı) reddedildi.

## K-049 · Kök adres blog düzeninde ana sayfa; analiz ayrı dosyada · 2026-12-01
Durum: Kullanıcı ana sayfanın blog düzeninde olmasını ve oradan diğer sitelere gidilmesini istedi.
Karar: Analiz `site/ucluk-devrimi.html`'e taşındı (`config.yaml` `site.analiz_sayfa`). Kök
`site/index.html`, günlük şablonuyla (`site/blog_sablon.html`) `src/blog.py` → `ana_sayfa_olustur`
tarafından üretilir: giriş, `ana_sayfa.projeler` kartları (analiz, fantezi, Alt/Üst, günlük) ve
günlükten en yeni `ana_sayfa.son_yazi` not. Ana sayfa ve günlük ortak bir menü paylaşır (`menu_html`);
analiz menüsündeki "Günlük" yerine "Ana sayfa" geldi. Fantezi ve Alt/Üst adresleri YAML çapalarıyla
tek yerde tutulur.
Gerekçe: Analiz dosyası kökte kalınca göreli yollar (`oyuncular/*.js`, `blog/`) değişmez. Ana sayfa
sayı içermez; altın kural analiz sayfası için geçerliliğini korur.
Alternatifler: Analizi `site/analiz/` alt dizinine taşımak (tüm göreli yollar ve oyuncu betikleri
değişirdi) ve ana sayfayı ayrı bir şablonla yazmak (günlükle iki ayrı tasarım) reddedildi.

## K-050 · Fantezi ve Alt/Üst aynı alan adı altında (Vercel rewrite) · 2026-12-01
Durum: Kullanıcı ayrı depolardaki iki siteyi bu sitenin içinde, aynı adres altında açmak istedi
(iframe yerine gerçek alt yol).
Karar: `vercel.json` `rewrites`: `/fantezi/*` → nbaplayersfantasyvalue-site.vercel.app (statik site,
tüm yolları göreli; değişiklik gerekmedi), `/altust/*` → nbaaltust.vercel.app/altust. Alt/Üst
(NbaWebsite, Next.js) `basePath: "/altust"` ile yeniden derlenir; eski adresleri `/altust/...`'a
yönlendirir. Menü, kartlar ve altbilgi site içi yolları kullanır (`site.fantezi_url`,
`site.alt_ust_url`).
Gerekçe: Tek alan adı: bağlantılar paylaşılabilir, adres çubuğu doğru, iframe'in depolama ve
yükseklik sorunları yok. `/alt-ust` Alt/Üst uygulamasında zaten bir sayfa olduğu için alt yol `/altust`.
Alternatifler: iframe (adres çubuğu sabit, Safari'de gömülü sitenin kayıtları ayrı) ve depoları tek
projede birleştirmek (üç farklı yapı: Python statik, Next.js, Python+Jinja) reddedildi.
Sınır: Alt/Üst tahminleri tarayıcıda alan adına göre saklanır; nbaaltust.vercel.app'te yapılmış
tahminler bu adreste görünmez. Fantezi sitesinin "PDF" bağlantısı (`../Deger.pdf`) kendi
yayınında da 404; bu proje kapsamında değil.
Ek (K-050, aynı gün): Yayından sonra `/fantezi/` ve `/altust` Vercel `NOT_FOUND` verdi; yeni sayfalar
yayında olduğu hâlde kök `vercel.json` kuralları uygulanmadı. Vercel projesinin kök dizini büyük
olasılıkla `site/`. Ayarlar API ile okunamadığı için kurallar `site/vercel.json`'a da kondu;
`test_vercel_yonlendirmeleri_esit` iki dosyanın aynı kalmasını denetler. Hangisinin okunduğu
kesinleşince diğeri kaldırılabilir.

## K-051 · Fantezi ve Alt/Üst bu depoya taşındı (projeler/) · 2026-12-01
Durum: Kullanıcı üç NBA projesini tek depoda toplamak ve eski depoları kaldırabilmek istedi.
Karar: `git subtree add` ile Nba_Players_FantasyValue → `projeler/fantezi`, NbaWebsite →
`projeler/altust`; iki deponun tüm commit geçmişi korunur. Her proje kendi Vercel projesiyle
yayınlanmaya devam eder; yalnızca bağlı depo ve kök dizin değişir (Fantezi:
`projeler/fantezi/output/site`, Alt/Üst: `projeler/altust`). Alt/Üst'ün `vercel.json`'undaki
`ignoreCommand`, klasörü değişmeyen commit'lerde Next.js derlemesini atlar. K-050'deki rewrite
adresleri değişmez (Vercel proje alan adları depoya bağlı değildir).
Gerekçe: Tek depo, tek geçmiş; ama üç farklı yapı (Python analiz, Python statik site, Next.js)
tek derlemeye zorlanmaz. Bu projenin kuralları (altın kural, fazlar) `projeler/`e uygulanmaz.
Alternatifler: Kodu geçmişsiz kopyalamak (geçmiş kaybolur) ve Fantezi'yi `site/fantezi/` altına
derlenmiş olarak koymak (üretim adımı bu deponun make'ine karışır) reddedildi.
Ek: K-050'de not edilen Fantezi PDF bağlantısı Fantezi tarafında düzeltildi (PDF artık sitenin içinde).

## K-052 · Üç sitede ortak tasarım dili, dosya temizliği · 2026-12-01
Durum: Kullanıcı tüm proje sayfalarının duyarlı, modern, bol animasyonlu ve görsel olarak bütün
olmasını, gereksiz dosyaların silinip bir dosya düzeni kurulmasını istedi.
Karar: Ana sitenin yüzen "NBA Projeleri" menüsü ve hareket dili (aşağıdan belir, sırayla gel,
kaydırınca aç) Fantezi ve Alt/Üst'e aynı ölçülerle taşındı; değerler `docs/TASARIM.md`'de tek
yerde yazılı. Kök `vercel.json` silindi: Vercel kök dizini `site/`, kurallar yalnızca
`site/vercel.json`'da okunuyor (K-050 eki); `test_vercel_yonlendirmeleri_esit` iki dosyanın eşitliği
yerine tek dosyayı ve kökte kopya olmamasını denetleyen `test_vercel_yonlendirmeleri` oldu.
Kullanılmayan `projeler/fantezi/output/ekran-goruntuleri/` silindi; `.playwright-mcp/` yok sayılır.
Gerekçe: Tek alan adında üç site tek yayın gibi görünmeli; ortak dosya paylaşmak üç ayrı derlemeyi
birbirine bağlayacağı için değerler belgelenip her sitede aynı yazıldı.
Alternatifler: Ortak CSS dosyasını alan adından yüklemek (siteler kendi adreslerinde ve çevrimdışı
bozulur) ve analiz projesinin klasörlerini `projeler/` altına taşımak (make, Vercel kök dizini,
notebook ve testlerdeki yollar kırılır) reddedildi.
Sınır: Alt/Üst'ün tarayıcı testleri gerçek saati kullanır; 20 Ekim 2026 kilidi geçtiği için
kilitlenmemiş akışı deneyen testler bugün değiştirilmemiş kodda da başarısız. Kilit tarihi geçici
olarak ileri alınınca 35 testten 32'si geçti; kalan ikisi (mobil özet resmi indirme) değiştirilmemiş
kodda da aynı şekilde başarısız, biri de geçici tarihi kontrol eden test.

## K-053 · Alt/Üst React'tan HTML'e; Fantezi ve Alt/Üst için ortak sade görünüm · 2026-12-02
Durum: Kullanıcı Fantezi ve Alt/Üst'ün görselliğinin sade, modern, bol animasyonlu, renk uyumlu ve
mobilde düzgün olmasını; React ile yazılmış Alt/Üst'ün HTML'e çevrilmesini ve gereken
kütüphanelerin kullanılmasını istedi.
Karar: Alt/Üst Next.js/React'tan çıkarıldı: dört statik HTML sayfası (`index`, `siralama`,
`alt-ust`, `ozet`), her birinin TypeScript betiği, Vite ile derleme (`dist/altust/`). İş mantığı,
veri, metinler ve PNG oluşturucu aynen kaldı. Kütüphaneler: SortableJS (dokunmatik dahil
sürükle-bırak; klavyeyle taşıma kendi kodu), Motion (giriş, kaydırınca açılma, sayaç, yaylanma),
Fontsource (fontlar derlemeyle gelir). CSS mobil öncelikli tek dosya. Uçtan uca testler sabit bir
tarihte çalışacak şekilde düzeltildi (kilit geçtiği için gerçek saatle kırılıyorlardı); 36/36
geçiyor. Fantezi'ye kütüphane eklenmedi: kendi kuralı (çevrimdışı, harici kütüphane yok, animasyon
150–250 ms) korunarak başlık, sekmeler, anahtarlar, kartlar ve tablo Alt/Üst ile aynı görünüme
getirildi. Ortak değerler `docs/TASARIM.md`'de.
Gerekçe: Kullanıcı isteği; React katmanı yalnızca arayüzdü, mantık zaten çerçeveden bağımsızdı.
Fantezi'nin mevcut animasyonları kütüphanesiz çalışıyor; kütüphane eklemek kuralını bozacak, yeni
bir şey kazandırmayacaktı.
Alternatifler: Alt/Üst'ü lit-html gibi bir şablon kütüphanesiyle yazmak (SortableJS'in DOM'u
taşımasıyla çakışır) ve elle yazılmış tek bir dev HTML dosyası (test edilen mantık ayrı modüllerde
kalmalı) reddedildi.
Not: Vercel'deki `nbaaltust` projesi `projeler/altust/vercel.json` ile Vite olarak derlenir
(çerçeve, komutlar ve çıktı dizini dosyada); panelde değişiklik gerekmez.

## K-054 · `/altust/` (sondaki eğik çizgiyle) yönlendirmesi · 2026-12-02
Durum: Yeni Alt/Üst yayınında `nba-ppg-tahmin.vercel.app/altust/` 404 verdi; aynı adres Alt/Üst
projesinin kendi alan adında 200. Ana sitenin `/altust/:path*` rewrite kuralı boş yolu sondaki
eğik çizgiyle eşleştirmiyor (K-050'deki `/fantezi/` durumunun aynısı; Next.js sürümünde de vardı).
Karar: `site/vercel.json`'a `/altust/` → `/altust` yönlendirmesi eklendi; `test_vercel_yonlendirmeleri`
bunu da denetler.
Gerekçe: Fantezi için çalışan çözümün aynısı; rewrite kuralını değiştirmekten daha az risklidir.

## K-055 · Vercel Python algılaması · 2026-12-02
Durum: Kök `vercel.json` silindikten sonra (K-052) `nba-ppg-tahmin-af4o` derlemesi "No python
entrypoint found" ile kırıldı. Kök dizin `site/` olsa da "Include files outside the root directory"
açık olduğundan Vercel depo kökündeki `requirements.txt`'yi görüp Python uygulaması arıyor.
Karar: Eski kök dosyadaki `"framework": null`, boş `installCommand` ve `buildCommand`
`site/vercel.json`'a taşındı; `test_vercel_yonlendirmeleri` bunları da denetler.
Gerekçe: K-052 kök dosyayı silerken yalnızca yönlendirmeleri taşıdı; Python algılamasını kapatan
satırlar (244d1b1) kayboldu.
Alternatifler: Kök `vercel.json`'u geri getirmek (kök dizin `site/` iken okunmaz) ve Vercel'de
"Include files outside the root directory"yi kapatmak (panel ayarı, depoda kayıt bırakmaz).

## K-056 · README'de canlı site görüntüleri ve kısa çıkarımlar · 2026-12-02
Durum: Kullanıcı README'nin web sitesinden görüntüler ve çıkarımlar içermesini istedi.
Karar: README başına canlı bağlantılar, açılış görüntüsü, altı maddelik "Kısaca" bölümü ve bölüm
bölüm site galerisi eklendi; görüntüler `docs/ekran-goruntuleri/` altında (1440 px masaüstü, 390 px
telefon, canlı siteden Playwright ile). Çıkarımlardaki sayılar mevcut "Ana bulgular"dan, yani
`reports/` dosyalarından alındı. Notebook grafikleri ayrıntılı bölümde kaldı.
Gerekçe: İşe alımcı README'nin ilk ekranında sonucu ve sitenin nasıl göründüğünü görmeli (CLAUDE.md §1).
Alternatifler: Görüntü alma betiğini depoya eklemek (Node bağımlılığı getirir; görüntüler nadiren
değişir) reddedildi. Görüntüler veriden üretilmediği için site değişince elle yenilenir.

## K-057 · Üç site tek Vercel projesinden · 2026-12-02
Durum: Kullanıcı Fantezi ve Alt/Üst'ün ayrı Vercel projelerini ve kaynak adreslerini
(nbaplayersfantasyvalue-site.vercel.app, nbaaltust.vercel.app) kaldırıp üç siteyi yalnızca bu
depodan, tek projeden yayınlamak istedi.
Karar: Ana Vercel projesine derleme adımı eklendi: `scripts/vercel_derle.sh` Fantezi'nin commit
edilmiş `output/site/` klasörünü `site/fantezi/`, Alt/Üst'ün Vite derlemesini (`npm ci && npm run
build`) `site/altust/` altına koyar; bu iki klasör git'e girmez. `site/vercel.json`'daki dış adrese
giden rewrite'lar kalktı; yerlerine Alt/Üst'ün temiz adresleri (`/altust`, `/altust/siralama`,
`/altust/alt-ust`, `/altust/ozet`) geldi. `ignoreCommand` site/, scripts/ ve iki proje klasöründen
biri değişince derler. `test_vercel_yonlendirmeleri` yeni düzeni denetler: dış adres yok, Vite'taki
her Alt/Üst sayfasının bir rewrite'ı var, derleme betiği iki klasörü kopyalıyor. K-050'deki proxy ve
K-051'deki "her proje kendi Vercel projesiyle" kararlarının yerini alır.
Gerekçe: Kullanıcı kararı (tek adres, tek proje). Derlenmiş dosyalar depoya konmadığı için Alt/Üst
kaynağı tek yerde kalır.
Bedeli: Alt/Üst derlemesi başarısız olursa ana site de yayınlanamaz (önceki yayın açık kalır); her
derlemede npm kurulumu çalışır; yerel `make site` iki projeyi içermez (`bash scripts/vercel_derle.sh`).
Vercel ayarı: "Include files outside the root directory" açık kalmalı; "Skip deployments when there
are no changes to the root directory" kapatılmalı, yoksa yalnızca projeler/ altını değiştiren push'lar
atlanır (bunu `ignoreCommand` üstleniyor).
Alternatifler: Derlenmiş Alt/Üst'ü `site/altust/` altına commit etmek (iki kopya, unutulunca eski
sürüm yayınlanır) ve ayrı projeleri korumak (kullanıcı istemedi) reddedildi.

## K-058 · Ana sitenin simgesi dosya olarak · 2026-12-02
Durum: Kullanıcı Vercel panelinde projenin yanında sitenin simgesini görmek istedi; panel Python
(framework) simgesini gösteriyordu. Ana sitenin simgesi sayfaya gömülü bir `data:` SVG'siydi; kökte
`/favicon.ico` yoktu, dışarıdan simge arayan araçlar bir şey bulamıyordu.
Karar: `site/favicon.svg` (Alt/Üst'ün `public/icon.svg` dosyasıyla aynı), `site/favicon.ico` ve
`site/apple-touch-icon.png` eklendi; `sablon.html` ve `blog_sablon.html` bunlara bağlanır.
`test_site_simgesi_dosya` dosyaları ve bağlantıları denetler.
Gerekçe: Tarayıcılar, paylaşım önizlemeleri ve barındırma panelleri simgeyi kökteki dosyadan okur.
Panelin simgeyi gerçekten göstermesi Vercel'e bağlıdır; Framework Preset de "Other" yapılmalıdır.
Alternatifler: `data:` adresini korumak (dış araçlar okuyamaz) reddedildi.

## K-059 · Yayın adresi nbablogwebsite.vercel.app · 2026-12-02
Durum: Tek projeye geçişten (K-057) sonra Vercel projesi yeniden kuruldu; eski adres
nba-ppg-tahmin.vercel.app artık hiçbir yayına bağlı değil (DEPLOYMENT_NOT_FOUND). Yeni adres
https://nbablogwebsite.vercel.app/ (kullanıcı bildirdi); 15 sayfa ve dosya 200 döndü.
Karar: README, docs/TASARIM.md ve iki projedeki açıklamalarda adres yenisiyle değiştirildi.
Önceki kararlardaki eski adres tarihsel kayıt olarak bırakıldı.
Gerekçe: Bağlantılar çalışan adrese gitmeli.

## K-060 · git push serbest (çalışma dalına) · 2026-12-04
Durum: Kurallar `git push`'u tamamen yasaklıyordu; bulut oturumunda yapılan iş push edilmeden
kayboluyor, kullanıcı her seferinde elle göndermek zorunda kalıyordu.
Karar: Kullanıcı kararıyla ajan çalışma dalına `git push` yapabilir. Zorla push (`--force`, `-f`)
ve `main`'e doğrudan push yasak kalır. CLAUDE.md §5 ve §7 ile İskelet.md §7 güncellendi.
`.claude/settings.json` içindeki `Bash(git push:*)` yasağını kullanıcı kendisi kaldıracak
(ajan izin ayarlarını değiştirmez).
Gerekçe: Kullanıcının açık isteği (2026-12-04).
Alternatifler: Yasağı korumak (iş kayboluyor); tam serbestlik (geçmişi yeniden yazma riski).
