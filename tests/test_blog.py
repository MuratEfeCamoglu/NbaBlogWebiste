"""NBA günlüğü (K-047): yazı okuma, sıralama, taslaklar ve sayfa üretimi."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

from src import blog
from src.ayarlar import KOK_DIZIN, ayarlari_yukle

AYAR = ayarlari_yukle()["blog"]


def _yaz(dizin: Path, ad: str, on_bilgi: str, govde: str = "Bir paragraf.") -> Path:
    dizin.mkdir(parents=True, exist_ok=True)
    yol = dizin / ad
    yol.write_text(f"---\n{on_bilgi}\n---\n{govde}\n", encoding="utf-8")
    return yol


def test_on_bilgi_ayir() -> None:
    """YAML ön bilgisi ve gövde ayrılır; ön bilgi yoksa hata."""
    bilgi, govde = blog.on_bilgi_ayir("---\nbaslik: A\ntarih: 2026-12-01\n---\nMetin\n")
    assert bilgi == {"baslik": "A", "tarih": dt.date(2026, 12, 1)}
    assert govde == "Metin"
    with pytest.raises(ValueError, match="Ön bilgi yok"):
        blog.on_bilgi_ayir("Ön bilgisiz metin")


def test_slug_turkce_harfleri_sadelestirir() -> None:
    """Türkçe harfler sadeleşir, boşluk ve noktalama tire olur."""
    assert blog.slug_yap("Çağrı Şöyle İyi Ğ!") == "cagri-soyle-iyi-g"
    with pytest.raises(ValueError):
        blog.slug_yap("!!!")


def test_okuma_suresi_ve_ozet() -> None:
    """Okuma süresi en az 1 dakika; özet ilk paragraftan, düz metin, kelime sınırında kesilir."""
    assert blog.okuma_suresi("kelime " * 400, 200) == 2
    assert blog.okuma_suresi("kısa", 200) == 1
    md = "## Başlık\n\n**Kalın** ve [bağlantı](https://x.y) içeren bir ilk paragraf.\n\nİkinci."
    assert blog.ozet_cikar(md, 500) == "Başlık"
    ozet = blog.ozet_cikar("**Kalın** ve [bağlantı](https://x.y) içeren uzun bir paragraf", 24)
    assert ozet == "Kalın ve bağlantı…"


def test_tarih_yazisi() -> None:
    """Türkçe ay ve gün adları."""
    assert blog.tarih_yazisi(dt.date(2026, 12, 1)) == "1 Aralık 2026, Salı"


def test_yazi_oku_zorunlu_alanlar(tmp_path: Path) -> None:
    """Başlık ve tarih zorunlu; tarih biçimi denetlenir; etiketler virgüllü metin olabilir."""
    with pytest.raises(ValueError, match="baslik"):
        blog.yazi_oku(_yaz(tmp_path, "a.md", "tarih: 2026-12-01"), AYAR)
    with pytest.raises(ValueError, match="tarih"):
        blog.yazi_oku(_yaz(tmp_path, "b.md", "baslik: B\ntarih: dün"), AYAR)
    y = blog.yazi_oku(_yaz(tmp_path, "Celtics Gecesi.md",
                           "baslik: C\ntarih: 2026-12-02\netiketler: Celtics, üçlük"), AYAR)
    assert y["slug"] == "celtics-gecesi" and y["etiketler"] == ["Celtics", "üçlük"]
    assert y["ozet"] == "Bir paragraf." and not y["taslak"]


def test_yazilari_topla_siralama_ve_taslaklar(tmp_path: Path) -> None:
    """En yeni önce; taslaklar ve `_` ile başlayan dosyalar varsayılan olarak alınmaz."""
    _yaz(tmp_path, "eski.md", "baslik: Eski\ntarih: 2026-11-01")
    _yaz(tmp_path, "yeni.md", "baslik: Yeni\ntarih: 2026-12-01")
    _yaz(tmp_path, "taslak.md", "baslik: T\ntarih: 2026-12-05\ntaslak: true")
    _yaz(tmp_path, "_sablon.md", "baslik: S\ntarih: 2026-12-06")
    assert [y["slug"] for y in blog.yazilari_topla(tmp_path, AYAR)] == ["yeni", "eski"]
    assert [y["slug"] for y in blog.yazilari_topla(tmp_path, AYAR, taslaklar=True)] == [
        "taslak", "yeni", "eski"]
    assert blog.yazilari_topla(tmp_path / "yok", AYAR) == []


def test_ayni_kisa_ad_hata(tmp_path: Path) -> None:
    """Kısa adı çakışan iki dosya (ör. Türkçe harf farkı) hata verir."""
    _yaz(tmp_path, "şut.md", "baslik: A\ntarih: 2026-12-01")
    _yaz(tmp_path, "sut.md", "baslik: B\ntarih: 2026-12-02")
    with pytest.raises(ValueError, match="kısa ad"):
        blog.yazilari_topla(tmp_path, AYAR)


def test_blog_olustur(tmp_path: Path) -> None:
    """Liste ve yazı sayfaları yazılır; başlık kaçışlanır, önceki/sonraki bağlantıları doğru,
    eski sayfalar silinir, şablon alanı kalmaz, yazıdaki `__X__` ifadesine dokunulmaz."""
    yazilar, cikti = tmp_path / "yazilar", tmp_path / "site_blog"
    _yaz(yazilar, "bir.md", "baslik: Birinci\ntarih: 2026-11-01", "`__KOD__` ve metin.")
    _yaz(yazilar, "iki.md", 'baslik: "<script>x</script> İkinci"\ntarih: 2026-12-01\n'
         'etiketler: [Celtics]\nmac: "BOS 112 - 108 NYK"')
    cikti.mkdir()
    (cikti / "eski.html").write_text("eski", encoding="utf-8")
    (cikti / "gorsel.jpg").write_bytes(b"x")
    yollar = blog.blog_olustur(yazilar, cikti, AYAR)
    assert sorted(p.name for p in yollar) == ["bir.html", "iki.html", "index.html"]
    assert not (cikti / "eski.html").exists() and (cikti / "gorsel.jpg").exists()
    liste = (cikti / "index.html").read_text(encoding="utf-8")
    assert "&lt;script&gt;" in liste and "<script>x</script>" not in liste
    assert liste.index("iki.html") < liste.index("bir.html")
    assert 'data-etiket="Celtics"' in liste and "BOS 112 - 108 NYK" in liste
    iki = (cikti / "iki.html").read_text(encoding="utf-8")
    assert 'href="bir.html"' in iki and 'href="../index.html"' in iki
    bir = (cikti / "bir.html").read_text(encoding="utf-8")
    assert "<code>__KOD__</code>" in bir
    for alan in blog.SABLON_ALANLARI:
        assert alan not in liste and alan not in iki


def test_bos_gunluk(tmp_path: Path) -> None:
    """Yazı yoksa yalnızca boş durum gösteren liste sayfası yazılır."""
    yollar = blog.blog_olustur(tmp_path / "yok", tmp_path / "cikti", AYAR)
    assert [p.name for p in yollar] == ["index.html"]
    assert "Henüz yazı yok" in yollar[0].read_text(encoding="utf-8")


def test_sayfa_doldur_eksik_alan_hata() -> None:
    """Şablonda zorunlu alan yoksa hata."""
    with pytest.raises(ValueError, match="alan yok"):
        blog.sayfa_doldur("<html>__ICERIK__</html>", dict.fromkeys(blog.SABLON_ALANLARI, ""))


@pytest.mark.rapor
def test_yayinlanan_gunluk() -> None:
    """Üretilmiş günlükte taslak sayfa yok, her yayınlanan yazının sayfası var ve analiz
    sayfası günlüğe bağlantı veriyor."""
    dizin = KOK_DIZIN / AYAR["dizin"]
    cikti = KOK_DIZIN / "site" / "blog"
    assert (cikti / "index.html").exists()
    hepsi = blog.yazilari_topla(dizin, AYAR, taslaklar=True)
    for y in hepsi:
        assert (cikti / f"{y['slug']}.html").exists() != y["taslak"], y["slug"]
    beklenen = {f"{y['slug']}.html" for y in hepsi if not y["taslak"]} | {"index.html"}
    assert {p.name for p in cikti.glob("*.html")} == beklenen
    ana = (KOK_DIZIN / "site" / "index.html").read_text(encoding="utf-8")
    assert 'href="blog/index.html"' in ana


def test_ana_sayfa_olustur(tmp_path: Path) -> None:
    """Kök ana sayfa (K-049): her proje kartı adresine bağlanır, menüde dış siteler var, en çok
    `son_yazi` not gösterilir ve günlük bağlantıları `blog/` altına gider; taslaklar görünmez."""
    tum = ayarlari_yukle()
    yazilar = tmp_path / "yazilar"
    for gun in range(1, 6):
        _yaz(yazilar, f"not-{gun}.md", f"baslik: Not {gun}\ntarih: 2026-11-0{gun}\netiketler: [A]")
    _yaz(yazilar, "taslak.md", "baslik: Gizli\ntarih: 2026-11-30\ntaslak: true")
    yol = blog.ana_sayfa_olustur(yazilar, tmp_path / "index.html", tum)
    html = yol.read_text(encoding="utf-8")
    for proje in tum["ana_sayfa"]["projeler"]:
        assert f'href="{proje["url"]}"' in html, proje["ad"]
    assert tum["site"]["fantezi_url"] in html and tum["site"]["alt_ust_url"] in html
    assert f'href="{tum["site"]["analiz_sayfa"]}"' in html
    son = int(tum["ana_sayfa"]["son_yazi"])
    assert html.count('class="yazi-kart"') == min(5, son)
    assert 'href="blog/not-5.html"' in html and 'href="blog/index.html#etiket=A"' in html
    assert "Gizli" not in html
    for alan in blog.SABLON_ALANLARI:
        assert alan not in html


def test_ana_sayfa_bos_gunluk(tmp_path: Path) -> None:
    """Yazı yoksa ana sayfa proje kartlarını ve boş durumu gösterir."""
    yol = blog.ana_sayfa_olustur(tmp_path / "yok", tmp_path / "index.html", ayarlari_yukle())
    html = yol.read_text(encoding="utf-8")
    assert "Henüz yazı yok" in html and 'class="proje-kart' in html


@pytest.mark.rapor
def test_yayinlanan_ana_sayfa() -> None:
    """Sitenin kökü blog düzenindeki ana sayfadır; analiz sayfası ayrı dosyada ve ana sayfaya
    geri bağlantı veriyor."""
    tum = ayarlari_yukle()
    site = KOK_DIZIN / "site"
    ana = (site / "index.html").read_text(encoding="utf-8")
    assert 'class="proje-kart' in ana and "NBA Üçlük Devrimi</title>" not in ana
    analiz = (site / tum["site"]["analiz_sayfa"]).read_text(encoding="utf-8")
    assert "<title>NBA Üçlük Devrimi</title>" in analiz and 'href="index.html"' in analiz
