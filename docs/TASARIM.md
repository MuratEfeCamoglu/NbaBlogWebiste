# NBA Projeleri — ortak tasarım dili

Üç site aynı alan adında (nba-ppg-tahmin.vercel.app) tek bir yayın gibi görünür: ana sayfa ve
Üçlük Devrimi analizi (`site/`), Fantezi 9-cat (`projeler/fantezi`, `/fantezi`) ve Alt/Üst
(`projeler/altust`, `/altust`). Üçü ayrı derlenir, ortak dosya paylaşmaz; görsel bütünlük bu
belgedeki değerlerin her sitede aynı yazılmasıyla sağlanır. Bir değer değişirse üç yerde de değişir.

| Site | Stil dosyası |
|---|---|
| Ana sayfa, günlük | `site/blog_sablon.html` (`<style>`) |
| Üçlük Devrimi | `site/sablon.html` (`<style>`) |
| Fantezi | `projeler/fantezi/templates/site/style.css` (`--renk-*` değişkenleri) |
| Alt/Üst | `projeler/altust/src/styles/main.css` (`:root` token'ları) |

## Renk

| Rol | Koyu | Açık |
|---|---|---|
| Zemin | `#0a1022` | `#f4f6fb` |
| Yüzey | `#111a33` | `#ffffff` |
| Yumuşak yüzey | `#18223f` | `#e9edf6` |
| Çizgi | `#243050` | `#dde3f0` |
| Metin | `#e8edf7` | `#0b1430` |
| Soluk metin | `#9aa6c2` | `#56617e` |
| Vurgu (top turuncusu) | `#ff7a3d` | `#c9531a` (metin), `#ff6a2b` (dolgu) |
| Saha mavisi | `#7ea6ff` | `#2a5bd7` |
| Artı / eksi | `#5fbf85` / `#ec7b7b` | `#2d7a4b` / `#b23a3a` |

Arka planda iki bulanık renk bulutu (turuncu sağ üstte, mavi sol altta) sayfanın arkasında sabit durur.
Alt/Üst yalnızca koyu temayı kullanır.

## Yazı

- **Unbounded**: başlıklar, logo, büyük rakamlar. Geniş bir font olduğu için başlıklarda
  `letter-spacing: -0.01em`, mobilde bir basamak küçük boyut.
- **Manrope**: gövde metni ve düğmeler.
- **JetBrains Mono**: küçük üst etiketler, veri ve kod.
- Günlük ve ana sayfadaki uzun okuma metinleri **Newsreader** (serif) ile yazılır.

Fantezi fontları yerel woff2 dosyalarıdır (çevrimdışı çalışma kuralı); Alt/Üst onları Fontsource
paketleriyle derlemeye katar; ana site Google Fonts'tan yükler.

## Üst menü: "NBA Projeleri"

Her sayfanın tepesinde aynı yüzen cam çubuk: solda turuncu top ve "NBA Projeleri" (ana sayfaya
gider), sağda **Günlük · Üçlük Devrimi · Fantezi · Alt/Üst**. Bulunulan site yumuşak yüzey
zeminiyle vurgulanır (`aria-current="page"`).

- Yapışkan (`position: sticky`), tepeden 12 px, 46 px yükseklik, tam yuvarlak köşe,
  `backdrop-filter: blur(16px) saturate(160%)`, yüzey rengi %72 opaklıkta.
- 640 px altında logo yazısı gizlenir, yalnızca top kalır; bağlantılar kendi içinde yatay kayar.
- Logonun üstüne gelince top yarım tur döner.
- Çubuğun altında yapışkan bir öğe varsa (Fantezi filtre çubuğu, Alt/Üst toplam çubuğu) o öğe
  çubuğun altına, tepeden 66 px'e oturur.

Analiz sayfası (`ucluk-devrimi.html`) aynı çubuğu bölüm bağlantılarıyla genişletir.

## Sayfa simgesi

Üç sitenin sekme simgesi aynı turuncu basketbol topudur (`#ff6a2b` dolgu, `#0b1430` çizgiler,
64 × 64 SVG). Ana site onu kökte dosya olarak sunar: `site/favicon.svg`, `site/favicon.ico` (16-64 px) ve `site/apple-touch-icon.png` (K-058); Fantezi `templates/site/favicon.svg`
(→ `output/site/assets/favicon.svg`), Alt/Üst `public/icon.svg` dosyasını kullanır. Alt/Üst'ün
`public/apple-icon.png` dosyası aynı topun 180 px açık zeminli hâlidir.

## Hareket

Ortak dil: **aşağıdan belir, sırayla gel, kaydırınca aç**. Hepsi `prefers-reduced-motion:
no-preference` içinde; hareket azaltılmışsa içerik doğrudan görünür.

| Öğe | Hareket |
|---|---|
| Üst menü | yukarıdan iner (`gel-ust`) |
| Sayfa başlığı blokları | 16 px aşağıdan, 80 ms arayla sırayla belirir (`gel`) |
| Kartlar | aynı giriş; üstüne gelince 2–3 px kalkar, turuncu gölge |
| Liste ve tablo satırları | ilk 16 satır 35 ms arayla belirir |
| Kaydırınca görünen bloklar | `IntersectionObserver` ile görünür alana girince açılır (`.acil` / `data-acil`) |
| Fantezi ilk 10 kartı | kategori çubukları tabandan büyür, değer sıfırdan sayar |
| Alt/Üst | Motion kütüphanesi: giriş, kaydırınca açılma, toplam galibiyet sayacı, seçilen taraf ve yıldızda kısa yaylanma, sürüklemede SortableJS animasyonu |

Ortak öğeler: marka çipi (sezon, ör. `25–26`, açık zemin üstünde koyu yazı) ve sayfa sekmeleri
(çerçeveli hap; seçili sekme açık zemin, koyu yazı). Mod ve görünüm anahtarları aynı "açık hap"
görünümünü kullanır. Kartlar ve yapışkan çubuklar yarı saydam cam yüzeydir (`backdrop-filter`).

Kurallar:

- Animasyonlar `backwards` dolgu kullanır: bitince öğede stil bırakmaz, sürükle-bırak ve hover
  dönüşümleri bozulmaz.
- Yerleşimi ölçülen alanlarda (Alt/Üst sıralama listesi) yalnızca opaklık değişir, öğe kaymaz.
- Sayfa açıldığında zaten ekranda olan bloklar gizlenmez; giriş animasyonu CSS'ten gelir
  (sunucuda üretilen içerik yanıp sönmez).
- Fantezi kendi testleriyle her animasyonu 150–250 ms ile sınırlar; zenginlik sıralama
  gecikmelerinden ve sayaçtan gelir.
