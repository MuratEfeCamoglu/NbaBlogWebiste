# NBA Üçlük Devrimi (2000-01 → 2025-26)

2000-01 sezonunda NBA'de atılan şutların yaklaşık altıda biri üçlüktü; 2025-26'da bu oran
beşte ikiyi geçti. Bu proje, 26 sezonluk oyuncu istatistiklerinden bu değişimin oyunun
matematiğini, ligin yapısını ve oyuncu verimini nasıl değiştirdiğini anlatıyor: önce şut başına
beklenen sayı ve lig geneli trendler, sonra üçlüğün kimin işi haline geldiği ve oyuncu tipleri
(KMeans), son olarak da şut profilinin oyuncu verimiyle ilişkisini açıklayan bir LightGBM modeli
(SHAP, kısmi bağımlılık, küçük bir karşı-olgusal bölüm). Analiz bir Jupyter notebook'ta adım adım
yürür, bulgular statik bir web sitesinde sunulur. Model sonuçları **ilişkiseldir, nedensel
değildir**. Aşağıdaki her sayı `reports/` altındaki bir dosyadan gelir.

> Not: Depo adı (`Nba_PPG_Tahmin`) projenin önceki hâlinden, yani gelecek sezon sayı ortalaması
> tahmininden kalmıştır. O amaç tamamen kaldırıldı (bkz. `KARARLAR.md` K-026); eski hâl git
> geçmişinde duruyor.

## Ana bulgular

**Lig geneli** — kaynak: `reports/bulgular.json`, `reports/lig_sezon.csv`

- Şutların üçlük payı (3PAr) 2000-01'de **%17,0** iken 2025-26'da **%41,5**. 100 hücumda üçlük
  denemesi **14,6**'dan **36,3**'e çıktı.
- Lig üçlük isabeti tüm dönem boyunca **%34,7-%36,7** bandında kaldı. Devrim üçlüğün daha
  isabetli hale gelmesinden değil, zaten daha verimli olan şutun çok daha sık seçilmesinden geldi.
- **2000-01'de bile** üçlük şut başına ikilikten fazla getiriyordu (**1,064** sayıya karşı
  **0,922**).
- Üçlük payı arttıkça ikiliklerin isabeti de yükseldi (2P% **%46,1** → **%55,0**). **2021-22,
  2022-23, 2024-25 ve 2025-26**'da ikilik, şut başına getiride üçlüğü yakaladı ya da geçti
  (2025-26: ikilik **1,101**, üçlük **1,079**).
- Aynı dönemde lig TS% **0,518** → **0,582**, 100 hücumda sayı **100,9** → **113,6**. İki eğri
  birlikte hareket ediyor; bu tek başına nedensellik göstermez.

![Şutların üçlük payı](reports/figures/lig_par3.png)

**Saha** — kaynak: `reports/bulgular.json`, `reports/bolge_sezon.csv`, `reports/bolge_donem.csv`

- Orta mesafenin şut payı 2000-01'de **%38,0**, 2025-26'da **%10,1**. Üçlük bölgelerinin (köşe +
  kavis) payı **%16,9** → **%41,5**. Pota altının payı neredeyse yerinde kaldı: **%29,4** → **%28,4**.
  Üçlüğe giden pay potaya yakın şutlardan değil, orta mesafeden eksildi.
- İkiliklerin içinde orta mesafenin payı **%45,7** → **%17,2**. Bu bileşim değişikliği 2P%
  artışıyla uyumlu, ama artışın ne kadarının bileşimden geldiğini bu veri ayırmaz.
- 2025-26'da şut başına sayı: pota altı **1,34**, köşe üçlük **1,16**, kavis üçlük **1,05**,
  boyalı alan **0,89**, orta mesafe **0,83** (en az getiren bölge).
- Veri takım × bölge toplamlarıdır (`LeagueDashTeamShotLocations`): bölge içi dağılım ve oyuncu
  bazında bölge yok.

![Dönemlere göre şut bölgeleri](reports/figures/saha_pay.png)

**Oyuncu şut haritaları** — kaynak: `reports/bulgular.json`, `reports/oyuncu_bolge.csv`

- 2000-01 → 2025-26 arasında toplam en çok üçlük deneyen **12** oyuncunun
  her şutu konumuyla (`ShotChartDetail`, 216.186 şut).
  Seçim yalnızca üçlük hacmine göredir; bu oyuncular ligi temsil etmez.
- En az 300 şutlu en az iki dönemi olan **12** oyuncunun
  **11** tanesinde orta mesafenin şut payı ilk dönemden son döneme düştü.
- Şutlarının en büyük kısmını üçlükten kullanan: **Stephen Curry** (%52,3).

![Oyuncu şut haritaları](reports/figures/oyuncu_sut_haritalari.png)

**Oyuncular** — kaynak: `reports/hacim.csv`, `reports/donem_liderleri.csv`, `reports/tipler.json`

- Maç başı en az 5 üçlük deneyen oyuncu sayısı 2000-01'de **10**, 2025-26'da **101** (GP ≥ 20,
  MIN ≥ 10). Artış birkaç uzmana değil, rotasyonun geneline yayıldı.
- Dönem liderleri: 2000-2004'te Ray Allen (maç başı **6,8** deneme); 2015-2019 ve 2020-2024'te
  Stephen Curry (**10,7** ve **11,8**).
- KMeans (k = **4**, 4-8 aralığında silüetle seçildi; skor **0,234**) dört tip buldu.
  "3-and-D / spot-up" tipinin payı **%20,1** → **%51,7**; "Rol oyuncusu" **%35,0** → **%12,6**,
  "Klasik uzun" **%15,3** → **%8,6**; "Top taşıyan yaratıcı" görece sabit (**%29,6** → **%27,1**).
  Ayrı bir "üçlük atan uzun" kümesi **çıkmadı**; silüet skorları düşük, kümeler betimseldir.

![Oyuncu tiplerinin payı](reports/figures/tip_paylari.png)

**Verim modeli** — kaynak: `reports/verim_metrikler.json`, `reports/karsi_olgusal.json`

İki hedef: **TS%** (genel şut verimi; formül gereği üçlüğü ödüllendirir) ve **2P%** (üçlükle
mekanik bağı olmayan kontrol hedefi).

| Hedef | Küme | Eğitim ortalaması MAE | Ridge MAE | LightGBM MAE | Ridge RMSE / R² | LightGBM RMSE / R² |
|---|---|---|---|---|---|---|
| TS% | Doğrulama (2020-22) | 0,0536 | 0,0388 | **0,0353** | 0,0512 / 0,173 | **0,0453 / 0,352** |
| TS% | Test (2023-25) | 0,0556 | **0,0377** | 0,0379 | 0,0499 / 0,128 | **0,0479 / 0,195** |
| 2P% | Doğrulama (2020-22) | 0,0731 | 0,0525 | **0,0476** | 0,0703 / 0,172 | **0,0637 / 0,321** |
| 2P% | Test (2023-25) | 0,0780 | **0,0519** | 0,0530 | 0,0703 / 0,126 | **0,0699 / 0,134** |

- LightGBM doğrulamada her iki kıyas modelini de yeniyor. Testte Ridge ile başa baş: MAE'de
  Ridge biraz önde, RMSE ve R²'de LightGBM önde. Testte LightGBM'in Ridge'i yendiği söylenemez.
- Tek başına en büyük SHAP payı **sezon yılı**nda (ortalama |SHAP| içinde TS% için **%28**,
  2P% için **%36**): ligin tamamının verimi yıllar içinde arttı. Ağaç modelleri eğitim yıllarının
  dışına ekstrapolasyon yapamadığı için test R²'nin düşük kalmasının olası bir nedeni bu.
- Kısmi bağımlılıkta 3PAr arttıkça tahmini TS% yükseliyor (3PAr 0 → 0,8: **0,539** → **0,576**),
  tahmini 2P% hafifçe düşüyor (**0,504** → **0,478**). Modele göre yüksek üçlük payıyla gelen
  verim daha isabetli ikiliklerle gelmiyor; bu, üçlüğün sayı değeriyle (aritmetik) ve iyi
  şutörlerin daha çok üçlük atmasıyla (seçim) uyumlu — bu veri ikisini ayıramaz.
- Karşı-olgusal (3PAr + 0,10, 2025-26): tahmini TS% değişimi oyuncuya göre **−0,0052** ile
  **+0,0071** arasında (ortalama oyuncu **+0,0045**); tahmini 2P% değişimi tüm seçilmiş oyuncularda
  negatif (ortalama oyuncu **−0,0067**). Bu, "daha çok üçlük atsaydı verimi böyle olurdu" demek
  değildir; modelin ilişkisel tahminidir.

![TS% ve 2P% için 3PAr kısmi bağımlılığı](reports/figures/kismi_par3.png)

## Yöntem

- **Veri:** NBA'in resmi istatistik servisi, [`nba_api`](https://github.com/swar/nba_api)
  `LeagueDashPlayerStats` (normal sezon, maç başı, `Base` + `Advanced`). Her sezon `data/raw/`
  altına önbelleğe alınır; önbellek varsa API'ye gidilmez. Aynı sezonda takas edilen oyuncular GP
  ağırlıklı tek satırda birleştirilir: `data/processed/birlesik_ham.csv`, **12.810** oyuncu-sezon.
- **Lig toplamları:** Σ(maç başı değer × GP), filtresiz. Takım maç sayısı veride olmadığı için
  payda hücumdur: `HUCUM = FGA − OREB + TOV + 0,44 × FTA`. Şut başına beklenen sayı: `2P% × 2` ve
  `3P% × 3` (%33,3'lük üçlük = %50'lik ikilik).
- **Oyuncu analizleri:** GP ≥ 20 ve MIN ≥ 10 (**9.605** oyuncu-sezon). Hacim eşikleri (3 / 5 / 8
  deneme), 5 yıllık dönem liderleri.
- **Oyuncu tipleri:** 3PAr, FTr, AST%, REB%, 36 dakikada blok, USG% standartlaştırılır; tüm
  sezonlar birlikte KMeans; k silüetle; adlar profillerden kural tabanlı ve deterministik.
- **Verim modeli:** öznitelikler 3PAr, FTr, USG%, AST%, REB%, yaş, dakika, sezon yılı. Yıl bazlı
  bölme: eğitim ≤ 2019-20, doğrulama 2020-21 … 2022-23, test 2023-24 … 2025-26 (rastgele bölme
  aynı sezonu iki tarafa dağıtırdı). Hiperparametreler ve erken durdurma yalnızca doğrulamayla;
  test bir kez, seçilen LightGBM ayarlarıyla kullanıldı ve `reports/test_kullanildi.flag` ile
  korunur. Yorumlama (SHAP, kısmi bağımlılık, karşı-olgusal) için LightGBM aynı ayarlarla
  2000-2025'in tamamında yeniden eğitildi. `OFF_RATING` hedef değil: oyuncunun değil, o sahadayken
  takımının verimidir.
- **Tekrar üretilebilirlik:** her yerde `random_state = 42`; temiz durumdan `make hepsi` tüm
  `reports/` dosyalarını ve siteyi aynı makinede bayt düzeyinde aynı üretir. Başka bir makinede
  LightGBM'in erken durdurması birkaç tur farklı durabilir; bu yüzden model sayıları son
  basamaklarda farklılaşabilir.

## Notebook

Analizin tamamı, çıktılarıyla birlikte: [`notebooks/ucluk_devrimi.ipynb`](notebooks/ucluk_devrimi.ipynb)

Sekiz bölüm: giriş ve veri · oyunun matematiği · lig geneli değişim · oyuncular · oyuncu tipleri ·
verim modeli · karşı-olgusal · sonuç ve sınırlar. Kod hücreleri yalnızca `src/` altındaki test
edilmiş fonksiyonları çağırır ve grafik çizer; `make notebook` notebook'u baştan, yerinde çalıştırır.

## Web sitesi

`site/index.html`, `reports/` çıktılarından `make site` ile üretilen tek sayfalık statik sitedir;
Vercel `site/` klasörünü olduğu gibi sunar (`vercel.json`, derleme adımı yok). Grafikler
tarayıcıda JSON'dan SVG olarak çizilir ve koyu temayı destekler.

- Yayın adresi: _(dağıtımdan sonra buraya eklenecek)_
- Sayfadaki her sayı bir dosyadan gelir. Metindeki sabit iddialar ("LightGBM doğrulamada Ridge'i
  yener", "2000-01'de bile" gibi) `anlati_kontrol` tarafından verilere karşı denetlenir; biri
  tutmazsa `make site` başarısız olur.

## Nasıl çalıştırılır

```bash
make kur     # .venv + sabit sürümlü bağımlılıklar
make hepsi   # veri → notebook → site (~1 dakika; data/raw önbelleğiyle ağ gerekmez)
make test-tam && make lint
```

Windows'ta Git Bash'te `./make <hedef>` veya `make.bat <hedef>` kullanın; GNU make yoksa aynı
`Makefile` `mini_make.py` ile çalıştırılır.

## Sınırlar

- **İlişkisel, nedensel değil.** İyi şutörlerin daha çok üçlüğe yönlendirilmesi (ters
  nedensellik) ve rol seçimi model ilişkilerinin içindedir.
- **TS% üçlüğü mekanik olarak ödüllendirir.** 3PAr–TS% ilişkisinin bir kısmı tanım gereğidir;
  2P% hedefi bunu dengelemek için var.
- **Şut bölgeleri kaba ve lig genelidir.** Beş bölge takım toplamlarından gelir; tek tek şut
  koordinatı yalnızca üçlük hacmine göre seçilen 12 oyuncu için var ve bu oyuncular ligi temsil
  etmez. Oyuncu analizleri ve model yalnızca
  2'lik / 3'lük ayrımını görür; 2P% artışının nedeni ayrıştırılamaz.
- **2000 öncesi yok.** Üçlük çizgisi 1979-80'de geldi; bu veri 2000-01'de başlar.
- **Lig toplamı bir yaklaşımdır.** Oyuncu satırlarından toplanır; hücum formülü yaklaşıktır,
  tempo gösterilmez.
- **Seçim etkisi.** Oyuncu analizleri ve model GP ≥ 20, MIN ≥ 10 olan oyuncu-sezonlarla sınırlı.
- **Kümeler betimsel.** Silüet skorları düşük; tipler sürekli bir yelpazenin kaba bölümlemesidir.

## Klasör yapısı

```
src/                  # test edilen hesaplama modülleri
  veri_topla.py       #   nba_api + önbellek + takas birleştirme
  lig.py              #   lig sezon tablosu, hücum, şut matematiği
  oyuncu.py           #   oyuncu oranları, hacim eşikleri, dönem liderleri
  saha.py             #   şut bölgeleri: sezon/dönem tabloları, saha geometrisi
  tipler.py           #   KMeans oyuncu tipleri
  verim_model.py      #   bölme, baseline'lar, LightGBM, test koruması, SHAP, karşı-olgusal
  web_sitesi.py       #   reports/ → site/index.html
notebooks/ucluk_devrimi.ipynb
reports/              # CSV/JSON bulgular, figures/*.png, test_kullanildi.flag
site/                 # sablon.html → index.html (Vercel)
tests/                # pytest (sentetik birim testleri + gerçek veri + çıktı testleri)
data/raw/             # API önbelleği (silinmez) · data/processed/ birleşik tablo
CLAUDE.md, İskelet.md, .claude/agents/Agent.md   # proje rehberi ve otonom ajan tanımı
KARARLAR.md           # her kararın gerekçesi
```
