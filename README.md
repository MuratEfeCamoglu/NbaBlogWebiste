# NBA Üçlük Devrimi (2000-01 → 2025-26)

**Canlı site:** https://nba-ppg-tahmin.vercel.app/ ·
**Analiz:** https://nba-ppg-tahmin.vercel.app/ucluk-devrimi.html ·
**Notebook:** [`notebooks/ucluk_devrimi.ipynb`](notebooks/ucluk_devrimi.ipynb)

![Analiz sayfasının açılışı](docs/ekran-goruntuleri/analiz-acilis.png)

## Kısaca: 6 çıkarım

Aşağıdaki sayıların hepsi `reports/` altındaki dosyalardan gelir; ayrıntılar ve kaynak dosyalar
[Ana bulgular](#ana-bulgular) bölümünde.

1. **Üçlük şutların küçük bir parçası olmaktan çıktı, beşte ikisi oldu.** Şutların üçlük payı
   2000-01'de **%17,0**, 2025-26'da **%41,5**.
2. **Devrim isabetten değil, şut seçiminden geldi.** Lig üçlük isabeti tüm dönem boyunca
   **%34,7-%36,7** bandında kaldı. Üçlük 2000-01'de bile şut başına ikilikten fazla getiriyordu
   (**1,061** sayıya karşı **0,922**); değişen, bu avantajın ne kadar kullanıldığı.
3. **Üçlüğe giden pay orta mesafeden geldi, potadan değil.** Orta mesafenin şut payı **%38,0** →
   **%10,1**; pota altı neredeyse yerinde (**%29,4** → **%28,4**). Ortalama ikilik potaya yaklaştı,
   ikilik isabeti **%46,1** → **%55,0**.
4. **Üçlüğün maliyeti düşünce takımlar onu daha çok seçti.** NBA 1994-95'te çizgiyi kısaltınca üçlük
   payı **27/27** takımda arttı, 1997-98'de geri alınca **28/29** takımda düştü. Projedeki tek
   nedensel kanıt bu doğal deney; o da yalnızca maliyet ile denenme sıklığı arasındaki bağ için.
5. **Ligin oyuncu profili değişti.** "3-and-D / spot-up" tipinin payı **%20,1** → **%51,7**,
   "Rol oyuncusu" **%35,0** → **%12,6**. Maç başı en az 5 üçlük deneyen oyuncu **10** → **101**.
6. **Model ilişki gösterir, neden göstermez.** LightGBM doğrulamada iki kıyas modelini de yendi,
   testte Ridge ile başa baş kaldı. Üçlük payı yüksek oyuncuların tahmini TS%'si yüksek, tahmini 2P%'si
   hafifçe düşük: bu, üçlüğün aritmetiğiyle ve iyi şutörlerin daha çok üçlük atmasıyla uyumlu; veri
   ikisini ayıramaz.

## Siteden görüntüler

Tüm grafikler tarayıcıda `reports/` verisinden SVG olarak çizilir. Görüntüler canlı siteden alındı.

| | |
|---|---|
| ![Şut matematiği](docs/ekran-goruntuleri/analiz-matematik.png) **Bir şut kaç sayı getirir?** Şut başına beklenen sayı, 1982-83'ten bugüne ikilik ve üçlük. | ![Lig geneli](docs/ekran-goruntuleri/analiz-lig.png) **Lig nasıl değişti?** Üçlük payı, 100 hücumda üçlük ve verim, 1979-80'den. |
| ![Doğal deney](docs/ekran-goruntuleri/analiz-deney.png) **Çizgi kısalınca ne oldu?** Her takımın üçlük payı ve kural değişen sezonlardaki tepki. | ![Şut bölgeleri](docs/ekran-goruntuleri/analiz-saha.png) **Üçlükler hangi şutların yerini aldı?** Beş bölgede şut payı, isabet ve şut başına sayı. |
| ![Oyuncu tipleri](docs/ekran-goruntuleri/analiz-tipler.png) **Kim azaldı, kim çoğaldı?** KMeans ile dört oyuncu tipi ve sezon içindeki payları. | ![Model](docs/ekran-goruntuleri/analiz-model.png) **Model ne diyor?** SHAP öznitelik etkileri, üçlük payının kısmi bağımlılığı, tüm metrikler. |

<p align="center">
  <img src="docs/ekran-goruntuleri/mobil-analiz.png" alt="Analiz sayfası telefonda" width="260">
  <br><sub>Sayfa telefonda da çalışır: geniş tablolar dar ekranda karta dönüşür.</sub>
</p>

**Aynı alan adındaki diğer sayfalar:** ana sayfa, Fantezi 9-cat oyuncu değerleri ve sezon öncesi
Alt/Üst tahmin oyunu (ayrıntı: [Web sitesi](#web-sitesi)).

| Ana sayfa | Fantezi 9-cat | Alt/Üst |
|---|---|---|
| ![Ana sayfa](docs/ekran-goruntuleri/ana-sayfa.png) | ![Fantezi](docs/ekran-goruntuleri/fantezi.png) | ![Alt/Üst](docs/ekran-goruntuleri/altust.png) |

## Proje hakkında

2000-01 sezonunda NBA'de atılan şutların yaklaşık altıda biri üçlüktü; 2025-26'da bu oran
beşte ikiyi geçti. Bu proje, 26 sezonluk oyuncu istatistiklerinden (grafiklerde 1996-97'ye
uzanır) ve 1979-80'e uzanan resmi takım toplamlarından bu değişimin oyunun matematiğini, ligin yapısını ve oyuncu verimini nasıl
değiştirdiğini anlatıyor: şut başına beklenen sayı ve lig geneli trendler, üçlük çizgisinin
geldiği yıllardan bugüne tarihçe, çizginin 1994-97'de kısaltılmasının yarattığı **doğal deney**,
şutların bölgelere ve mesafeye göre dağılımı, üçlüğün kimin işi haline geldiği ve oyuncu tipleri
(KMeans), son olarak da şut profilinin oyuncu verimiyle ilişkisini açıklayan bir LightGBM modeli
(SHAP, kısmi bağımlılık, küçük bir karşı-olgusal bölüm). Analiz bir Jupyter notebook'ta adım adım
yürür, bulgular statik bir web sitesinde sunulur. Model sonuçları **ilişkiseldir, nedensel
değildir**; nedensel okumaya yaklaşan tek kanıt doğal deneydir. Aşağıdaki her sayı `reports/`
altındaki bir dosyadan gelir.

> Not: Depo adı (`Nba_PPG_Tahmin`) projenin önceki hâlinden, yani gelecek sezon sayı ortalaması
> tahmininden kalmıştır. O amaç tamamen kaldırıldı (bkz. `KARARLAR.md` K-026); eski hâl git
> geçmişinde duruyor.

## Ana bulgular

**Lig geneli** — kaynak: `reports/bulgular.json`, `reports/lig_sezon.csv` (resmi takım toplamları)

- Şutların üçlük payı (3PAr) 2000-01'de **%17,0** iken 2025-26'da **%41,5**. 100 hücumda üçlük
  denemesi **14,5**'ten **36,1**'e çıktı; sayıların üçlükten gelen payı **%15,3** → **%34,5**.
- Lig üçlük isabeti tüm dönem boyunca **%34,7-%36,7** bandında kaldı. Devrim üçlüğün daha
  isabetli hale gelmesinden değil, zaten daha verimli olan şutun çok daha sık seçilmesinden geldi.
- **2000-01'de bile** üçlük şut başına ikilikten fazla getiriyordu (**1,061** sayıya karşı
  **0,922**).
- Üçlük payı arttıkça ikiliklerin isabeti de yükseldi (2P% **%46,1** → **%55,0**). **2021-22,
  2022-23, 2024-25 ve 2025-26**'da ikilik, şut başına getiride üçlüğü yakaladı ya da geçti
  (2025-26: ikilik **1,100**, üçlük **1,079**).
- Aynı dönemde lig TS% **0,518** → **0,581**, 100 hücumda sayı **100,2** → **112,7**, tempo
  (takım maçı başına hücum) **94,6** → **102,6**. Eğriler birlikte hareket ediyor; bu tek başına
  nedensellik göstermez.

![Şutların üçlük payı](reports/figures/lig_par3.png)

**Lig toplamı: oyuncu satırları mı, resmi takım toplamları mı?** — kaynak:
`reports/toplam_karsilastirma.csv`, `reports/hucum_karsilastirma.csv`

- Projenin ilk sürümü lig toplamlarını oyuncu satırlarından topluyordu. Resmi takım toplamlarıyla
  karşılaştırınca şut ve sayıda fark en çok **%0,20**; top kayıplarında ise oyuncu toplamı her
  sezon eksik, en çok **%5,5** (takıma yazılan top kayıpları hiçbir oyuncunun satırında yok). Bu,
  100 hücumda sayıyı en çok **0,88** sayı yüksek gösteriyordu. Lig tablosu artık takım
  toplamlarından.
- Formülle hesaplanan hücum (`FGA − OREB + TOV + 0,44 × FTA`) NBA'in resmi hücum sayısından her
  sezon **%1,3-%1,9** yüksek.

**Tarihçe ve doğal deney** — kaynak: `reports/lig_tarihce.csv`, `reports/dogal_deney.json`,
`reports/takim_artis_paylari.csv`

- 1979-80'de sayıların yalnızca **%2,1**'i üçlükten geliyordu. Şut denemelerinin kayıtlı olduğu
  ilk sezonda (1982-83; API daha önceki üç sezon için deneme vermiyor) 3P% **%23,8**'di: bir üçlük
  denemesi **0,71**, bir ikilik **0,98** sayı getiriyordu. Üçlük şut başına ilk kez **1989-90**'da
  ikilikten fazla getirdi; o sezon şutların yalnızca **%7,6**'sı üçlüktü.
- NBA 1994-95'te çizgiyi her noktada 22 feet'e indirdi, 1997-98'de geri aldı. Çizgi kısalınca
  3PAr **%11,7** → **%18,8** (43 yıllık değişimin en büyük artışı) ve **27/27** takımda arttı;
  geri gelince **%21,2** → **%15,9** (en büyük düşüş) ve **28/29** takımda düştü (iki işaret
  testi de p < 0,0001). Kural değişmeyen 41 sezonda takımların ortalama **%63**'ü üçlük payını
  artırıyor (**%40-%87**). Açılıp kapanan bir kuralın iki yönde de beklenen tepkiyi üretmesi,
  üçlüğün maliyeti ile ne kadar denendiği arasındaki bağ için nedensel bir kanıttır; 2000 sonrası
  artışın nedenlerini ya da üçlüğün verime etkisini sınamaz.
- Şut bölgesi verisi 1996-97'de başlıyor ama kısa çizgiyi tanımıyor (o sezon bölge verisinde
  üçlük payı **%10,7**, resmi istatistikte **%21,2**); bu yüzden köşe/kavis karşılaştırması
  yapılmadı.

![Kısa çizgi doğal deneyi](reports/figures/dogal_deney.png)

**Saha** — kaynak: `reports/bulgular.json`, `reports/bolge_sezon.csv`, `reports/bolge_donem.csv`,
`reports/mesafe_sezon.csv`

- Orta mesafenin şut payı 2000-01'de **%38,0**, 2025-26'da **%10,1**. Üçlük bölgelerinin (köşe +
  kavis) payı **%16,9** → **%41,5**. Pota altının payı neredeyse yerinde kaldı: **%29,4** → **%28,4**.
  Üçlüğe giden pay potaya yakın şutlardan değil, orta mesafeden eksildi.
- İkiliklerin içinde orta mesafenin payı **%45,7** → **%17,2**. 2P%'nin **8,9** puanlık artışı
  ayrıştırıldı: **3,1** puanı (**%35**) bu bileşimden, **5,8** puanı (**%65**) bölgelerin kendi
  isabetinden geldi (pota altı **%60,0** → **%67,1**, boyalı alan **%37,0** → **%44,6**).
- 5 feet'lik dilimlerde en çok pay kaybeden **15–19 ft** (**%21,3** → **%4,9**), en çok kazanan
  **25–29 ft** (**%7,6** → **%25,9**); potaya 5 feet'ten yakın şutlar **%31,7** → **%32,1**.
- Mesafe dilimleri 1996-97'den var ve kısa çizgiyi de gösteriyor: çizginin 22 feet olduğu son
  sezonda (1996-97) şutların **%20,8**'i 20–24 ft, **%1,8**'i 25–29 ft diliminden atıldı; çizgi
  geri gelince (1997-98) **%13,8** ve **%7,0**.
- 2025-26'da şut başına sayı: pota altı **1,34**, köşe üçlük **1,16**, kavis üçlük **1,05**,
  boyalı alan **0,89**, orta mesafe **0,83** (en az getiren bölge).

![Mesafe dağılımı ve 2P% ayrıştırması](reports/figures/mesafe_ayristirma.png)

![Dönemlere göre şut bölgeleri](reports/figures/saha_pay.png)

**Oyuncu şut haritaları** — kaynak: `reports/bulgular.json`, `reports/oyuncu_bolge.csv`,
`reports/harita_oyunculari.csv`, `reports/orta_mesafe_tarihce.csv`

- 2000-01 → 2025-26 arasında toplam en çok üçlük deneyen **30** oyuncunun
  her şutu konumuyla (`ShotChartDetail`, **494.260** şut). Bu oyunculardan **6**'sının 2000 öncesi
  sezonları da haritada; şut koordinatları kısa çizginin kapandığı **1997-98**'den başlar.
  Seçim yalnızca üçlük hacmine göredir; bu oyuncular ligi temsil etmez.
- En az 300 şutlu en az iki dönemi olan **30** oyuncunun
  **26** tanesinde orta mesafenin şut payı ilk dönemden son döneme düştü.
- Şutlarının en büyük kısmını üçlükten kullanan: **Kyle Korver** (%61,6).
- Tüm oyuncuların bölge toplamlarında (`LeagueDashPlayerShotLocations`, **9.605** oyuncu-sezon):
  maç başı en az 3 orta mesafe deneyen oyuncu **128** → **21**, aynı eşikte üçlükçü **58** →
  **236**; üçlükçüler orta mesafecileri ilk kez **2012-13**'te geçti (1997-98'de orta mesafeci
  **135**, üçlükçü **49**). Orta mesafe payı dört oyuncu tipinin **dördünde** de düştü.
- Sitede oyuncu fotoğrafları NBA'in portre servisinden bağlantıyla gösterilir, depoya kopyalanmaz.

![Oyuncu şut haritaları](reports/figures/oyuncu_sut_haritalari.png)

**Oyuncular** — kaynak: `reports/hacim.csv`, `reports/hacim_tarihce.csv`,
`reports/donem_liderleri.csv`, `reports/tipler.json`, `reports/tip_paylari_tarihce.csv`

- Maç başı en az 5 üçlük deneyen oyuncu sayısı 2000-01'de **10**, 2025-26'da **101** (GP ≥ 20,
  MIN ≥ 10). Artış birkaç uzmana değil, rotasyonun geneline yayıldı.
- 2000 öncesinde de aynı eşik kısa çizgiye tepki veriyor: çizginin 22 feet olduğu son sezonda
  (1996-97) **24** oyuncu, çizgi geri gelince (1997-98) **4** oyuncu.
- Dönem liderleri: 1996-97 → 1999-00'da Jason Williams (maç başı **6,3** deneme); 2000-2004'te
  Ray Allen (**6,8**); 2015-2019 ve 2020-2024'te Stephen Curry (**10,7** ve **11,8**).
- KMeans (k = **4**, 4-8 aralığında silüetle seçildi; skor **0,234**) dört tip buldu.
  "3-and-D / spot-up" tipinin payı **%20,1** → **%51,7**; "Rol oyuncusu" **%35,0** → **%12,6**,
  "Klasik uzun" **%15,3** → **%8,6**; "Top taşıyan yaratıcı" görece sabit (**%29,6** → **%27,1**).
  Ayrı bir "üçlük atan uzun" kümesi **çıkmadı**; silüet skorları düşük, kümeler betimseldir.
- 1996-97 → 1999-00 oyuncu-sezonları kümelemeye katılmadı; aynı ölçek ve küme merkezleriyle
  mevcut tiplere sonradan atandı. "3-and-D / spot-up" payı kısa çizginin son sezonunda **%23,4**,
  ertesi sezon **%17,1**.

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
- Karşı-olgusal (3PAr + 0,10, 2025-26, en çok dakika alan **20** oyuncu + ortalama oyuncu):
  tahmini TS% değişimi oyuncuya göre **−0,0052** ile **+0,0146** arasında (ortalama
  oyuncu **+0,0045**); tahmini 2P% değişimi **21** satırın **20** tanesinde
  negatif (ortalama oyuncu **−0,0067**). Bu, "daha çok üçlük atsaydı verimi böyle olurdu" demek
  değildir; modelin ilişkisel tahminidir.

![TS% ve 2P% için 3PAr kısmi bağımlılığı](reports/figures/kismi_par3.png)

## Yöntem

- **Veri:** NBA'in resmi istatistik servisi, [`nba_api`](https://github.com/swar/nba_api)
  `LeagueDashPlayerStats` (normal sezon, maç başı, `Base` + `Advanced`). Her sezon `data/raw/`
  altına önbelleğe alınır; önbellek varsa API'ye gidilmez. Aynı sezonda takas edilen oyuncular GP
  ağırlıklı tek satırda birleştirilir: `data/processed/birlesik_ham.csv`, **12.810** oyuncu-sezon.
  1996-97 → 1999-00 oyuncu-sezonları ayrı bir dosyada (`birlesik_erken.csv`) tutulur ve yalnızca
  betimsel grafiklerde kullanılır; model ve kümeleme 2000-01'de başlar.
- **Lig toplamları:** her franchise'ın resmi yıllık takım toplamları (`TeamYearByYearStats`,
  1979-80 → 2025-26) toplanır. Hücum `HUCUM = FGA − OREB + TOV + 0,44 × FTA`; tempo takım maçı
  başına hücum. Resmi hücum sayısı (`LeagueDashTeamStats`, Advanced) yalnızca formülü sınamak
  için. Şut başına beklenen sayı: `2P% × 2` ve `3P% × 3` (%33,3'lük üçlük = %50'lik ikilik).
- **Şut konumu:** takım × bölge ve 5 feet'lik mesafe toplamları (`LeagueDashTeamShotLocations`),
  her oyuncunun bölge toplamları (`LeagueDashPlayerShotLocations`), en çok üçlük deneyen 30
  oyuncunun tek tek şutları (`ShotChartDetail`).
- **Doğal deney:** kısa çizginin açıldığı ve kapandığı iki geçişte her takım kendi önceki
  sezonuyla karşılaştırılır; kesin işaret testi ve kural değişmeyen sezonların dağılımı (plasebo).
- **Oyuncu analizleri:** GP ≥ 20 ve MIN ≥ 10 (**9.605** oyuncu-sezon). Hacim eşikleri (3 / 5 / 8
  deneme), 5 yıllık dönem liderleri.
- **Oyuncu tipleri:** 3PAr, FTr, AST%, REB%, 36 dakikada blok, USG% standartlaştırılır;
  2000-01 → 2025-26 sezonları birlikte KMeans; k silüetle; adlar profillerden kural tabanlı ve
  deterministik. 2000 öncesi oyuncu-sezonlar aynı ölçek ve merkezlerle en yakın tipe atanır.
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

Sekiz bölüm: giriş ve veri · oyunun matematiği · lig geneli değişim (resmi toplamlar, 1979-80'den
tarihçe, doğal deney, şut haritası, mesafe ve 2P% ayrıştırması) · oyuncular · oyuncu tipleri ·
verim modeli · karşı-olgusal · sonuç ve sınırlar. Kod hücreleri yalnızca `src/` altındaki test
edilmiş fonksiyonları çağırır ve grafik çizer; `make notebook` notebook'u baştan, yerinde çalıştırır.

## Web sitesi

Site üç parçadan oluşur ve hepsi `make site` ile üretilir; Vercel `site/` klasörünü olduğu gibi
sunar. Tek bir Vercel projesi var: derleme adımı (`scripts/vercel_derle.sh`) Fantezi'nin hazır
dosyalarını `site/fantezi/` altına kopyalar, Alt/Üst'ü derleyip `site/altust/` altına koyar.

- **Ana sayfa** (`site/index.html`, kök adres): günlükle aynı blog düzeninde; projelere giden
  kartlar ve günlükten son notlar. Kartlar bu analize, NBA Günlüğü'ne ve diğer NBA projelerime
  gider: [fantezi 9-cat oyuncu değerleri](https://nba-ppg-tahmin.vercel.app/fantezi/index.html) ve
  [sezon öncesi Alt/Üst tahmin oyunu](https://nba-ppg-tahmin.vercel.app/altust). Proje listesi
  `config.yaml` → `ana_sayfa.projeler`.
- **Analiz** (`site/ucluk-devrimi.html`): `reports/` çıktılarından üretilen tek sayfalık analiz.
  Grafikler tarayıcıda JSON'dan SVG olarak çizilir ve koyu temayı destekler.
- **NBA Günlüğü** (`site/blog/`): kişisel notlar.
- **Diğer projeler** (`projeler/`): Fantezi 9-cat (`projeler/fantezi`, Python → statik site) ve
  Alt/Üst (`projeler/altust`, HTML + TypeScript, Vite) bu depoda, geçmişleriyle birlikte duruyor. Ayrı
  Vercel projeleri yok: ana projenin derlemesi ikisini `/fantezi/` ve `/altust` altına koyar (K-057). Kurulum ve testler için klasörlerdeki README'lere bakın.

- Yayın adresi: **https://nba-ppg-tahmin.vercel.app/** · analiz:
  **https://nba-ppg-tahmin.vercel.app/ucluk-devrimi.html**
- Açılıştaki saha, 1997-98'den bugüne her sezonda şutların bölgelere dağılımını noktalarla
  oynatır; sezon şeridinden tek sezon seçilebilir. Grafikler verisi olan her yerde 2000 öncesine
  uzanır: lig 1979-80'den, oyuncu sayıları, tipler ve mesafe dilimleri 1996-97'den, bölgeler ve
  şut haritaları 1997-98'den. Metindeki karşılaştırmalar 2000-01'den başlar.
- Sayfa telefon, tablet ve masaüstüne uyar: geniş tablolar dar ekranda karta dönüşür, açılıştaki
  sezon şeridinde parmak kaydırarak sezon seçilir.
- Analiz sayfasındaki her sayı bir dosyadan gelir. Metindeki sabit iddialar ("LightGBM doğrulamada
  Ridge'i yener", "2000-01'de bile" gibi) `anlati_kontrol` tarafından verilere karşı denetlenir; biri
  tutmazsa `make site` başarısız olur.

## NBA Günlüğü (blog)

`site/blog/` kişisel bir NBA günlüğüdür; ana sayfadaki "Günlük" bağlantısıyla açılır. Yazılar
analizden ayrıdır: yazarın notlarıdır, analiz sayfasındaki veri denetimleri onlara uygulanmaz.

Yeni not eklemek için `blog/yazilar/` altına bir Markdown dosyası koyun (örnek:
`blog/yazilar/ornek-taslak.md`). Dosya adı sayfa adresi olur.

```markdown
---
baslik: Celtics'in üçlük gecesi
tarih: 2026-12-01
etiketler: [Celtics, üçlük]
mac: "BOS 112 - 108 NYK"   # isteğe bağlı
---
Notun gövdesi (Markdown).
```

`make site` (ya da yalnızca günlük için `make blog`) sayfaları üretir. `taslak: true` olan notlar
yayınlanmaz; önizlemek için `python -m src.blog --taslaklar`, sonra yeniden `make site`.

## Nasıl çalıştırılır

```bash
make kur     # .venv + sabit sürümlü bağımlılıklar
make hepsi   # veri → notebook → site (~1 dakika; data/raw önbelleğiyle ağ gerekmez)
make test-tam && make lint
```

Windows'ta Git Bash'te `./make <hedef>` veya `make.bat <hedef>` kullanın; GNU make yoksa aynı
`Makefile` `mini_make.py` ile çalıştırılır.

## Sınırlar

İlk sürümdeki dört sınır (şut bölgeleri, erken dönem, nedensellik, lig toplamı) bu sürümde
veriyle ele alındı; kalanlar:

- **Model ilişkiseldir.** İyi şutörlerin daha çok üçlüğe yönlendirilmesi (ters nedensellik) ve rol
  seçimi model ilişkilerinin içindedir. Nedensel kanıt yalnızca doğal deneyden gelir ve o da
  üçlüğün maliyeti ile ne kadar denendiğiyle sınırlıdır; 1994-95'teki diğer kural değişiklikleri
  ayrıştırılamaz, kontrol ligi yoktur.
- **TS% üçlüğü mekanik olarak ödüllendirir.** 3PAr–TS% ilişkisinin bir kısmı tanım gereğidir;
  2P% hedefi bunu dengelemek için var.
- **Model hâlâ yalnızca 2'lik / 3'lük ayrımını görür.** Test seti bir kez kullanıldığı için
  öznitelikler sonradan değiştirilmedi. 2P% artışı bileşim ve bölge içi isabet olarak ayrıştırıldı;
  bölge içi isabetin neden arttığı ayrıştırılamaz.
- **Erken dönem kısmi.** Şut denemesi kaydı 1982-83'te, oyuncu istatistikleri 1996-97'de, bölge
  ve şut koordinatları 1997-98'de başlar (1996-97 bölge verisi kısa çizgiyi tanımaz). 2000 öncesi
  oyuncu-sezonlar yalnızca grafiklerdedir: tiplere sonradan atandılar, model 2000-01'de başlar.
- **Hücum sayısı bir tahmindir.** Resmi hücum sayısından %1,3-%1,9 yüksek; 1996-97 öncesinde resmi
  sayı olmadığı için tüm tarihçede aynı formül kullanıldı.
- **Seçim etkisi.** Oyuncu analizleri ve model GP ≥ 20, MIN ≥ 10 olan oyuncu-sezonlarla sınırlı.
- **Kümeler betimsel.** Silüet skorları düşük; tipler sürekli bir yelpazenin kaba bölümlemesidir.

## Klasör yapısı

```
src/                  # test edilen hesaplama modülleri
  veri_topla.py       #   nba_api + önbellek + takas birleştirme
  lig.py              #   lig sezon tablosu, hücum, şut matematiği
  oyuncu.py           #   oyuncu oranları, hacim eşikleri, dönem liderleri
  saha.py             #   şut bölgeleri: sezon/dönem tabloları, saha geometrisi
  tipler.py           #   KMeans oyuncu tipleri, erken sezonların tiplere atanması
  verim_model.py      #   bölme, baseline'lar, LightGBM, test koruması, SHAP, karşı-olgusal
  web_sitesi.py       #   reports/ → site/ucluk-devrimi.html (analiz)
  blog.py             #   blog/yazilar/*.md → site/blog/ (NBA günlüğü) + site/index.html (ana sayfa)
blog/yazilar/         # günlük notları (Markdown)
notebooks/ucluk_devrimi.ipynb
reports/              # CSV/JSON bulgular, figures/*.png, test_kullanildi.flag
site/                 # sablon.html → ucluk-devrimi.html, blog_sablon.html → index.html + blog/ (Vercel)
  vercel.json         #   tek Vercel projesi: derleme betiği, /fantezi ve /altust adresleri
scripts/vercel_derle.sh  # Vercel derlemesi: Fantezi ve Alt/Üst'ü site/ altına koyar
tests/                # pytest (sentetik birim testleri + gerçek veri + çıktı testleri)
data/raw/             # API önbelleği (silinmez) · data/processed/ birleşik tablo
projeler/             # aynı alan adında sunulan diğer NBA projeleri (kendi testleri ve Vercel projeleri)
  fantezi/            #   Fantezi 9-cat değerleri: Python → statik output/site/ → /fantezi
  altust/             #   Sezon öncesi Alt/Üst tahmin oyunu: HTML + TypeScript (Vite) → /altust
docs/TASARIM.md       # üç sitenin ortak tasarım dili: renkler, fontlar, üst menü, hareket
docs/ekran-goruntuleri/  # README'deki canlı site görüntüleri
CLAUDE.md, İskelet.md, .claude/agents/Agent.md   # proje rehberi ve otonom ajan tanımı
KARARLAR.md           # her kararın gerekçesi
```
