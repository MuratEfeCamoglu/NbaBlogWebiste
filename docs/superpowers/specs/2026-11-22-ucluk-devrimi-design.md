# Tasarım: NBA Üçlük Devrimi (PPG tahmininin yerine)

Tarih: 2026-11-22 · Durum: onaylandı (builder kontrolünden geçti)

## 1. Amaç ve neden

Proje, NBA oyuncularının gelecek sezon sayı ortalamasını tahmin eden bir sistemdi (PPG). Bu
amaç **tamamen kaldırılıyor**. Yerine şu soruyu cevaplayan bir veri bilimi / makine öğrenmesi
çalışması geliyor:

> 2000'lerden bu yana artan üçlük sayısı oyunun verimliliğini, ligin yapısını ve oyunun
> matematiğini nasıl değiştirdi? Hem lig geneli hem oyuncular üzerinden.

- **ML çalışması bir Jupyter notebook'ta** yapılır ve hikâyeyi adım adım anlatır.
- **Web sitesi** (mevcut statik site, Vercel'de) PPG tahminlerinin yerine bu bulguları ve
  "bu nasıl yapıldı" anlatımını gösterir.
- Bir portföy projesi: okuyan biri 5 dakikada hikâyeyi ve yöntemi anlamalı.

## 2. Hedefler, hedef olmayanlar, anti-hedefler

**Hedefler**
1. Lig geneli: sezon sezon üçlük hacmi, üçlük deneme oranı (3PAr), şut başına beklenen sayı
   (2'lik vs 3'lük), TS%, hücum reytingi, tempo trendleri.
2. Oyuncu düzeyi: üçlük atan oyuncu sayısının yayılması, dönemlerin üçlük liderleri,
   oyuncu tiplerinin (kümeleme) zaman içinde dağılımı.
3. Açıklayıcı model: diğer etkenler sabitken üçlük oranının oyuncu verimine (TS%, hücum
   reytingi) etkisi; SHAP ile yorumlama.
4. Küçük karşı-olgusal bölüm: "bu oyuncu daha fazla üçlük atsaydı modele göre verimi ne
   olurdu?"
5. Uçtan uca tekrar üretilebilir: `make hepsi` notebook'u çalıştırır, siteyi üretir.

**Hedef olmayanlar**
- Gelecek sezon tahmini (PPG ya da üçlük sayısı). Eski PPG pipeline'ı geri gelmez.
- 2000 öncesi (1979 üçlük çizgisi, 90'lar kısaltılmış çizgi) — veri yok; metinde tek
  paragrafla bağlam olarak anılır.
- Şut konumu (köşe üçlüğü, mid-range): veride yalnızca 2'lik/3'lük ayrımı var. "Mid-range'in
  ölümü" iddia edilmez; yalnızca "2'lik şutlar" denir.

**Anti-hedefler (teknik olarak çalışsa bile başarısızlık sayılır)**
- Regresyon sonuçlarını nedensellik gibi sunmak. Karşı-olgusal bölüm açıkça "modelin
  ilişkisel tahmini" olarak etiketlenir.
- TS%'nin üçlükle mekanik ilişkisini (üçlük 3 sayı olduğu için TS% formülü onu zaten
  ödüllendirir) gizlemek. Bu, hikâyenin "matematik" kısmında açıkça anlatılır ve hücum
  reytingi ikinci hedef olarak bunu dengeler.
- Sitede bir proje dosyasından gelmeyen, elle yazılmış sayı.

## 3. Kısıtlar

- Veri: mevcut `data/raw/` önbelleği (2000-01 → 2025-26, `Base` + `Advanced`, PerGame).
  Yeni API çağrısı gerekmez. `data/raw/` silinmez.
- Lig toplamları oyuncu satırlarından hesaplanır (maç başı × GP toplamı). LeagueDashPlayerStats
  tüm oyuncuları içerdiği için bu, lig toplamına yakın bir yaklaşımdır; sitede not düşülür.
- Takas edilen oyuncular: mevcut `data/processed/birlesik_ham.csv` birleştirme mantığı
  (GP ağırlıklı, oyuncu-sezon başına tek satır) korunur.
- Python, CPU, `random_state = 42`, kod standartları (CLAUDE.md §5) aynen geçerli.
- Site statik kalır (Vercel `outputDirectory: site`), ağ erişimi gerektirmez.

## 4. Yaklaşımlar

| Yaklaşım | Ne yapar | Artı | Eksi |
|---|---|---|---|
| **A) Açıklayıcı model + oyuncu tipleri** | Lig matematiği + KMeans oyuncu tipleri + LightGBM/SHAP ile üçlüğün verime etkisi | Doğrudan "nasıl etkiledi" sorusunu cevaplar, görsel hikâyeye uygun | Nedensellik iddiası kurulamaz |
| B) Tahmin modeli | Oyuncunun gelecek sezon üçlük denemesini tahmin | Mevcut pipeline'a benzer | "Etki" sorusunu cevaplamaz |
| C) Karşı-olgusal simülasyon | "Daha çok üçlük atsaydı?" | İlgi çekici | Tek başına zayıf nedensellik |

**Seçilen: A + küçük bir C bölümü** (kullanıcının seçimi). C, A'daki regresyon modelini
kullanır ve sınırlamalarıyla birlikte sunulur.

## 5. Kullanıcının kararları

- PPG tahmini tamamen kaldırılır; site yalnızca üçlük devrimini anlatır.
- Odak: 2000 sonrası, lig geneli + oyuncular, verim / lig / matematik etkisi.
- ML Jupyter notebook üzerinden yapılır.
- Yaklaşım A + küçük C.

## 6. Tasarım

### 6.1 Mimari

```
data/raw/ (önbellek, değişmez)
   └─ src/veri_topla.py  (korunur)  →  data/processed/oyuncu_sezon.csv (hedef sütunu yok)
src/lig.py         lig geneli sezon tablosu ve "şut matematiği"
src/oyuncu.py      oyuncu düzeyi öznitelikler (3PAr, FTr, per-36 vb.), dönem liderleri
src/tipler.py      KMeans oyuncu tipleri + zaman içinde tip payları
src/verim_model.py LightGBM regresyon, zamansal bölme, SHAP, karşı-olgusal simülasyon
notebooks/ucluk_devrimi.ipynb   hikâyeyi anlatır; yukarıdaki modülleri çağırır,
                                grafikleri ve reports/*.json çıktılarını yazar
src/web_sitesi.py  reports/ çıktılarıyla site/sablon.html'i doldurur → site/index.html
```

Hesaplama mantığı `src/` modüllerinde yaşar (test edilebilir); notebook anlatır ve
çağırır. Doğruluğun kaynağı `src/` + `make`'tir; notebook `make notebook` ile
`jupyter nbconvert --execute` üzerinden baştan çalıştırılır, böylece çıktıları her zaman
güncel koddan üretilir.

### 6.2 Notebook bölümleri

1. **Giriş ve veri:** kaynak, kapsam, filtreler (GP ≥ 20, MIN ≥ 10 oyuncu analizleri için;
   lig toplamlarında filtre yok).
2. **Oyunun matematiği:** sezon sezon 2'lik ve 3'lük isabet yüzdeleri, şut başına beklenen
   sayı (2P% × 2 vs 3P% × 3). Üçlüğün %33,3 isabetle bile %50'lik 2'liğe eşit olduğu
   eşik çizgisi. TS% formülünün üçlüğü nasıl ödüllendirdiği.
3. **Lig geneli değişim:** 3PAr (şutların yüzde kaçı üçlük), 100 hücumda üçlük denemesi,
   lig TS%, lig hücum verimi (100 hücumda sayı); 2000 → 2025. Kırılma noktası (ör. 2014-15
   sonrası eğim) betimsel olarak gösterilir.
   *Payda kararı (builder kontrolü sonrası):* veride takım maç sayısı olmadığı için
   "takım başına maç başı" oranlar kullanılmaz. Hücum sayısı oyuncu toplamlarından standart
   formülle tahmin edilir: `HUCUM = FGA − OREB + TOV + 0,44 × FTA`. Tüm lig oranları bu
   toplamlardan türetilir; elle yazılmış maç/takım sayısı yoktur. Tempo (maç başı hücum)
   bu yüzden gösterilmez.
4. **Oyuncular:** sezon başına ≥ 3 / ≥ 5 / ≥ 8 üçlük deneyen oyuncu sayısı; dönem dönem
   (ör. 5 yıllık dilimler) en çok üçlük deneyen oyuncular ve isabetleri; 3PAr dağılımının
   yayılması.
5. **Oyuncu tipleri (KMeans):** öznitelikler: 3PAr, FTr, AST%, REB%, 36 dk başına blok,
   USG%. Standartlaştırılır; k, 4-8 arasında silüet skoruyla seçilir; tüm sezonlar birlikte
   kümelenir (betimsel). Kümelere profillerine göre isim verilir (ör. "üçlük atan uzun",
   "3-and-D kanat"). Grafik: sezon sezon tiplerin payı.
6. **Verim modeli (LightGBM + SHAP):** iki ayrı model, iki hedef:
   - **TS%** — oyuncunun genel şut verimi (üçlüğü formül gereği ödüllendirir).
   - **2'lik isabet yüzdesi (2P%)** — üçlükle mekanik bağı yok; "daha çok üçlük atan
     oyuncunun 2'likleri de daha mı verimli (alan açılması / şut seçimi)?" sorusunu sınar.
     *(Builder kontrolü sonrası karar: Advanced tablosundaki `OFF_RATING` oyuncunun kendi
     verimi değil, sahadayken takımın 100 hücumdaki sayısı olduğu için model hedefi olarak
     kullanılmaz.)*
   Öznitelikler: 3PAr, FTr, USG%, AST%, REB%, yaş, dakika, sezon yılı (lig bağlamı).
   Zamansal bölme: eğitim ≤ 2019, doğrulama 2020-2022, test 2023-2025.
   **Yorumlama modeli LightGBM'dir (sabit).** Ridge ve "sezon ortalaması" yalnızca
   kıyas için baseline'dır; LightGBM doğrulamada onları yenmezse bu dürüstçe raporlanır.
   Hiperparametreler doğrulamayla seçilir, test bir kez bu modelle kullanılır ve sitedeki
   metrik tablosu bu test sonuçlarıdır. Ardından SHAP, kısmi bağımlılık ve karşı-olgusal
   için LightGBM aynı ayarlarla **2000-2025'in tamamında yeniden eğitilir** (sezon yılı
   özniteliği güncel sezonları doğru görsün diye).
   SHAP özet ve 3PAr için kısmi bağımlılık grafiği.
7. **Karşı-olgusal (küçük C):** seçilmiş birkaç oyuncu ve "ortalama oyuncu" için 3PAr'ı
   +0,10 artırıp modelin TS% / hücum reytingi tahminindeki değişim. Açık uyarı:
   ilişkisel, nedensel değil; veri aralığı dışına çıkılmaz (3PAr 0-1 ile kırpılır).
8. **Sonuç ve sınırlar.**

### 6.3 Çıktılar

- `reports/figures/*.png` — notebook grafikleri.
- `reports/lig_sezon.csv`, `reports/tipler.json`, `reports/verim_metrikler.json`,
  `reports/karsi_olgusal.json`, `reports/bulgular.json` — sitenin okuduğu sayılar.
- `site/index.html` (+ `site/figures/` altına kopyalanan grafikler).
- **Commit edilenler:** Vercel'de derleme adımı olmadığı için `site/` içeriği git'e girer.
  Notebook, GitHub'da okunabilsin diye `make notebook` tarafından **yerinde, çıktılarıyla**
  çalıştırılır ve öyle commit edilir. Sitedeki notebook bağlantısının GitHub adresi
  `config.yaml`'da tutulur (depo adı değişebilir).

### 6.4 Web sitesi

Tek sayfa, mevcut şablon stilinde, bölümler:
1. **Açılış:** 2000-01 ve 2025-26'da şutların yüzde kaçının üçlük olduğu (3PAr, iki büyük
   sayı) ve 100 hücumda üçlük denemesi.
2. **Matematik:** şut başına beklenen sayı grafiği + kısa açıklama.
3. **Lig nasıl değişti:** 3PAr, 100 hücumda üçlük, lig TS%, lig hücum verimi grafikleri.
4. **Oyuncular:** dönem liderleri tablosu, hacim yayılması grafiği.
5. **Oyuncu tipleri:** tip payları grafiği, her tipin kısa tanımı ve örnek oyuncular.
6. **Model ne diyor:** SHAP / kısmi bağımlılık, metrik tablosu (baseline'larla).
7. **Ya daha çok üçlük atsaydı?:** karşı-olgusal tablo ve uyarı.
8. **Bu nasıl yapıldı:** veri kaynağı, notebook akışı, modeller, bölme, tekrar üretme
   komutları, notebook'a bağlantı (GitHub).
9. **Sınırlar:** şut konumu yok, 2000 öncesi yok, nedensellik yok, lig toplamı yaklaşımı.

### 6.5 Kaldırılanlar

`src/hedef.py`, `src/oznitelik.py`, `src/baseline.py`, `src/bolme.py` (yeni bölme
`verim_model.py` içine), `src/model.py`, `src/tahmin.py`, `src/kadro.py`, `src/pdf_rapor.py`,
`src/yorumla.py`, `src/eda.py`, `app/streamlit_app.py`, ilgili testler, PPG raporları
(`reports/tahmin_2026_27.*`, `metrikler.json`, `hata_analizi.md` vb.), `models/`.
Git geçmişi eski hâli saklar.

CLAUDE.md, İskelet.md ve `.claude/agents/Agent.md` yeni amaca göre yeniden yazılır
(fazlar, kapılar, sınırlar, makullük kontrolleri). README baştan yazılır.

### 6.6 Testler ve makullük kontrolleri

- Birim testleri (sentetik veri): lig toplamı hesapları, 3PAr/FTr/TS% formülleri,
  kümeleme deterministikliği (`random_state`), zamansal bölmenin ayrıklığı, karşı-olgusal
  kırpma.
- Gerçek veri testleri: 2025 lig 3PAr > 2000 lig 3PAr; lig 3P% 0,30-0,40 aralığında; lig
  TS% 0,50-0,60 aralığında; şut başına beklenen sayı 0,9-1,2 aralığında; lig hücum verimi
  100 hücumda 95-120 aralığında.
- Notebook duman testi: `make notebook` exit 0 ve beklenen `reports/` dosyaları oluşuyor.
- Lint: ruff (notebook dahil değil).

## 7. Bağımlılıklar

`requirements.txt`'ye eklenecek: `jupyter` (nbconvert + ipykernel için), `nbformat`.
Çıkarılacak: `streamlit` (uygulama kalkıyor). `nba_api` kalır (önbellek eksikse).

## 8. Builder'a bırakılanlar

- Küme sayısı ve küme isimleri (silüet skoru + profil yorumu).
- Grafiklerin görsel detayları, renkler (mevcut site stiliyle uyumlu).
- Dönem dilimlerinin tam sınırları.
- Karşı-olgusal bölümde gösterilecek oyuncuların seçimi (ör. her tipten bilinen bir isim).

## 9. Kullanıcıya ait kalanlar

- GitHub deposunun adı hâlâ `Nba_PPG_Tahmin`; yeniden adlandırmak ve Vercel'e yeniden
  dağıtmak kullanıcının işi. `git push` yapılmaz.
