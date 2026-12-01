---
baslik: Örnek not (taslak)
tarih: 2026-12-01
etiketler: [örnek, nasıl yazılır]
mac: "BOS 112 - 108 NYK"
taslak: true
---
Bu dosya bir taslaktır ve yayınlanmaz (`taslak: true`). Yeni bir not için bu dosyayı kopyalayıp
adını değiştir, ön bilgiyi doldur ve `taslak` satırını sil. Dosya adı sayfa adresi olur:
`celtics-gecesi.md` → `blog/celtics-gecesi.html`.

## Ön bilgi alanları

- `baslik` ve `tarih` (YYYY-AA-GG) zorunlu.
- `etiketler` isteğe bağlı; günlük sayfasında bu etiketlerle süzülebilir.
- `mac` isteğe bağlı; skor tabelası gibi gösterilir.
- `ozet` isteğe bağlı; yazılmazsa ilk paragraftan alınır.
- `kapak` isteğe bağlı görsel: bir adres ya da `site/blog/gorseller/` altına koyduğun dosya
  (`gorseller/kapak.jpg`).

## Yazarken

Gövde Markdown'dır: **kalın**, *italik*, [bağlantı](https://www.nba.com), listeler, tablolar ve
görseller kullanılabilir.

> Alıntılar böyle görünür: kısa, akılda kalan bir cümle için.

---

Önizleme için taslakları da yayınla: `.venv/Scripts/python.exe -m src.blog --taslaklar`.
Bitince `make site` taslakları yeniden kaldırır.
