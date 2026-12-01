"""Kişisel NBA günlüğü: `blog/yazilar/*.md` dosyalarından `site/blog/` sayfalarını üretir (K-047).

Aynı şablonla sitenin kök ana sayfasını da (`site/index.html`, K-049) yazar: projelere giden
kartlar (analiz, fantezi, Alt/Üst, günlük) ve günlükten son notlar.

Her yazı, başında YAML ön bilgisi olan bir Markdown dosyasıdır:

    ---
    baslik: Celtics'in üçlük gecesi
    tarih: 2026-12-01
    etiketler: [Celtics, üçlük]
    ozet: İsteğe bağlı kısa özet; yoksa ilk paragraftan alınır.
    mac: "BOS 112 - 108 NYK"      # isteğe bağlı, skor tabelası gibi gösterilir
    kapak: gorseller/kapak.jpg    # isteğe bağlı görsel (site/blog/ altına göre ya da URL)
    taslak: true                  # isteğe bağlı; taslaklar yayınlanmaz
    ---
    Yazının gövdesi (Markdown).

Yazılar yazarın kişisel notlarıdır; analiz sayfasındaki `anlati_kontrol` ve "her sayı bir rapor
dosyasından gelir" kuralı bu sayfalara uygulanmaz. Üretilen sayfalar dosyadan (file://) da açılır:
tüm bağlantılar görelidir. Ağ erişimi gerekmez.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import logging
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

import mistune
import yaml

from src.ayarlar import KOK_DIZIN, ayarlari_yukle, loglama_kur

LOG = logging.getLogger(__name__)

SITE_DIZIN = KOK_DIZIN / "site"
SABLON_YOLU = SITE_DIZIN / "blog_sablon.html"
CIKTI_DIZIN = SITE_DIZIN / "blog"
ANA_SAYFA_YOLU = SITE_DIZIN / "index.html"
SABLON_ALANLARI: tuple[str, ...] = (
    "__SAYFA_BASLIK__", "__ACIKLAMA__", "__KOK__", "__GOVDE_SINIF__", "__SITE_BASLIK__",
    "__MENU__", "__ALTBILGI__", "__ICERIK__")

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül",
         "Ekim", "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
_TR_HARF = str.maketrans("çğıöşüÇĞİÖŞÜâîû", "cgiosucgiosuaiu")
_ON_BILGI = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)(.*)\Z", re.S)
_MD = mistune.create_markdown(escape=False, plugins=["strikethrough", "table", "url"])


# --- Okuma ------------------------------------------------------------------------------------

def on_bilgi_ayir(metin: str) -> tuple[dict[str, Any], str]:
    """Markdown metnini (ön bilgi sözlüğü, gövde) olarak ayırır.

    Ön bilgi dosyanın başında `---` satırları arasındaki YAML'dır; yoksa veya sözlük değilse
    ValueError fırlatır.
    """
    eslesme = _ON_BILGI.match(metin.lstrip("﻿"))
    if not eslesme:
        raise ValueError("Ön bilgi yok: dosya '---' ile başlayan bir YAML bloğuyla başlamalı")
    bilgi = yaml.safe_load(eslesme.group(1)) or {}
    if not isinstance(bilgi, dict):
        raise ValueError("Ön bilgi bir anahtar: değer listesi olmalı")
    return bilgi, eslesme.group(2).strip()


def slug_yap(metin: str) -> str:
    """Dosya adından URL'de kullanılacak kısa ad üretir (Türkçe harfler sadeleşir)."""
    s = metin.translate(_TR_HARF).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    if not s:
        raise ValueError(f"Kısa ad üretilemedi: {metin!r}")
    return s


def duz_metin(markdown: str) -> str:
    """Markdown'dan biçimsiz düz metin çıkarır (özet ve kelime sayımı için)."""
    s = re.sub(r"```.*?```", " ", markdown, flags=re.S)
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", s)              # görseller
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)            # bağlantılar → metni
    s = re.sub(r"<[^>]+>", " ", s)                            # HTML etiketleri
    s = re.sub(r"^\s{0,3}(#{1,6}|>|[-*+]|\d+\.)\s*", "", s, flags=re.M)
    s = re.sub(r"[*_`~|]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def okuma_suresi(markdown: str, hiz: int) -> int:
    """Tahmini okuma süresi (dakika, en az 1); `hiz` dakikada kelime."""
    kelime = len(duz_metin(markdown).split())
    return max(1, round(kelime / hiz))


def ozet_cikar(markdown: str, uzunluk: int) -> str:
    """İlk paragrafın düz metni; `uzunluk` karakterden uzunsa kelime sınırında kesilir (…)."""
    paragraflar = [p for p in re.split(r"\n\s*\n", markdown) if duz_metin(p)]
    if not paragraflar:
        return ""
    ilk = duz_metin(paragraflar[0])
    if len(ilk) <= uzunluk:
        return ilk
    kesik = ilk[:uzunluk].rsplit(" ", 1)[0].rstrip(",;:.-–—")
    return kesik + "…"


def _tarih(deger: Any, dosya: str) -> dt.date:
    """Ön bilgideki tarihi date'e çevirir (YAML tarihi veya 'YYYY-AA-GG' metni)."""
    if isinstance(deger, dt.datetime):
        return deger.date()
    if isinstance(deger, dt.date):
        return deger
    try:
        return dt.date.fromisoformat(str(deger).strip())
    except ValueError as hata:
        raise ValueError(f"{dosya}: tarih YYYY-AA-GG biçiminde olmalı, gelen: {deger!r}") from hata


def yazi_oku(yol: Path, ayar: dict[str, Any]) -> dict[str, Any]:
    """Tek bir yazı dosyasını okur; alanları doğrular ve HTML gövdeyi hazırlar.

    Zorunlu alanlar: `baslik`, `tarih`. Dönen sözlük: slug, baslik, tarih (date), etiketler,
    ozet, mac, kapak, taslak, okuma (dakika), govde_html.
    """
    bilgi, govde = on_bilgi_ayir(yol.read_text(encoding="utf-8"))
    baslik = str(bilgi.get("baslik") or "").strip()
    if not baslik:
        raise ValueError(f"{yol.name}: 'baslik' alanı zorunlu")
    if "tarih" not in bilgi:
        raise ValueError(f"{yol.name}: 'tarih' alanı zorunlu")
    etiketler = bilgi.get("etiketler") or []
    if isinstance(etiketler, str):
        etiketler = [e for e in (x.strip() for x in etiketler.split(",")) if e]
    govde_html = _MD(govde)
    govde_html = govde_html.replace("<img ", '<img loading="lazy" decoding="async" ')
    return {
        "slug": slug_yap(yol.stem),
        "baslik": baslik,
        "tarih": _tarih(bilgi["tarih"], yol.name),
        "etiketler": [str(e).strip() for e in etiketler if str(e).strip()],
        "ozet": (str(bilgi.get("ozet") or "").strip()
                 or ozet_cikar(govde, int(ayar["ozet_uzunluk"]))),
        "mac": str(bilgi.get("mac") or "").strip(),
        "kapak": str(bilgi.get("kapak") or "").strip(),
        "taslak": bool(bilgi.get("taslak", False)),
        "okuma": okuma_suresi(govde, int(ayar["okuma_hizi"])),
        "govde_html": govde_html,
    }


def yazilari_topla(dizin: Path, ayar: dict[str, Any],
                   taslaklar: bool = False) -> list[dict[str, Any]]:
    """Dizindeki `*.md` yazılarını en yeniden eskiye sıralı döndürür.

    `_` ile başlayan dosyalar (ör. şablonlar) atlanır; taslaklar yalnızca `taslaklar=True` ise
    alınır. Aynı kısa ada sahip iki yazı ValueError'dır. Dizin yoksa boş liste döner.
    """
    if not dizin.exists():
        return []
    yazilar = [yazi_oku(p, ayar) for p in sorted(dizin.glob("*.md")) if not p.name.startswith("_")]
    if not taslaklar:
        yazilar = [y for y in yazilar if not y["taslak"]]
    gorulen: set[str] = set()
    for y in yazilar:
        if y["slug"] in gorulen:
            raise ValueError(f"Aynı kısa ada sahip iki yazı var: {y['slug']}")
        gorulen.add(y["slug"])
    return sorted(yazilar, key=lambda y: (y["tarih"], y["slug"]), reverse=True)


# --- Biçimlendirme ----------------------------------------------------------------------------

def tarih_yazisi(tarih: dt.date) -> str:
    """'1 Aralık 2026, Salı' biçimi."""
    return f"{tarih.day} {AYLAR[tarih.month - 1]} {tarih.year}, {GUNLER[tarih.weekday()]}"


def _e(metin: str) -> str:
    return html.escape(metin, quote=True)


def _tarih_damgasi(tarih: dt.date, buyuk: bool = False) -> str:
    """Skor tabelası gibi tarih karosu: büyük gün, altta ay ve gün adı."""
    sinif = "damga buyuk" if buyuk else "damga"
    return (f'<time class="{sinif}" datetime="{tarih.isoformat()}">'
            f'<span class="gun">{tarih.day:02d}</span>'
            f'<span class="ay">{AYLAR[tarih.month - 1][:3]} {tarih.year}</span>'
            f'<span class="hafta">{GUNLER[tarih.weekday()][:3]}</span></time>')


def _mac_cipi(mac: str) -> str:
    return f'<span class="mac" title="Maç">{_e(mac)}</span>' if mac else ""


def _etiket_baglantilari(etiketler: list[str], kok: str) -> str:
    return "".join(f'<a class="etiket-cip" href="{kok}index.html#etiket={quote(e)}">#{_e(e)}</a>'
                   for e in etiketler)


def liste_icerigi(yazilar: list[dict[str, Any]], ayar: dict[str, Any]) -> str:
    """Günlük ana sayfasının gövdesi: başlık, etiket süzgeci, aylara göre gruplu yazılar."""
    parca = ['<header class="blog-bas">',
             f'<span class="ust-etiket">{_e(ayar["baslik"])}</span>',
             '<h1>Sahadan <span class="vurgu">notlar</span></h1>',
             f'<p class="giris">{_e(ayar["alt_baslik"])}</p>']
    if yazilar:
        ilk = min(y["tarih"] for y in yazilar)
        parca.append(f'<p class="sayac"><b>{len(yazilar)}</b> yazı · ilk not '
                     f'{ilk.day} {AYLAR[ilk.month - 1]} {ilk.year}</p>')
        etiketler = sorted({e for y in yazilar for e in y["etiketler"]}, key=str.casefold)
        if etiketler:
            parca.append('<div class="suzgec" role="group" aria-label="Etikete göre süz">'
                         '<button type="button" class="aktif" data-etiket="">Tümü</button>'
                         + "".join(f'<button type="button" data-etiket="{_e(e)}">#{_e(e)}</button>'
                                   for e in etiketler) + "</div>")
    parca.append("</header>")
    if not yazilar:
        parca.append('<div class="bos"><span class="top" aria-hidden="true"></span>'
                     "<h2>Henüz yazı yok</h2><p>İlk not yakında burada.</p></div>")
        return "\n".join(parca)

    parca.append('<div class="akis">')
    ay_anahtari = None
    for i, y in enumerate(yazilar):
        anahtar = (y["tarih"].year, y["tarih"].month)
        if anahtar != ay_anahtari:
            if ay_anahtari is not None:
                parca.append("</ol></section>")
            ay_n = sum(1 for z in yazilar if (z["tarih"].year, z["tarih"].month) == anahtar)
            parca.append(f'<section class="ay-grup"><h2 class="ay-baslik">'
                         f'{AYLAR[anahtar[1] - 1]} {anahtar[0]}<span>{ay_n} yazı</span></h2>'
                         '<ol class="yazilar">')
            ay_anahtari = anahtar
        parca.append(_yazi_karti(y, i, ""))
    parca.append("</ol></section></div>")
    return "\n".join(parca)


def _yazi_karti(y: dict[str, Any], i: int, onek: str) -> str:
    """Listede bir yazının kartı; `onek` günlük dizinine giden yoldur ("" ya da "blog/")."""
    taslak = '<span class="taslak-cip">Taslak</span>' if y["taslak"] else ""
    return (
        f'<li class="yazi-kart" style="--i:{i}" '
        f'data-etiketler="{_e("|".join(y["etiketler"]))}">'
        f'{_tarih_damgasi(y["tarih"])}'
        '<div class="yazi-govde">'
        f'<h3><a href="{onek}{y["slug"]}.html">{_e(y["baslik"])}</a>{taslak}</h3>'
        + (f'<p class="ozet">{_e(y["ozet"])}</p>' if y["ozet"] else "")
        + f'<div class="meta">{_mac_cipi(y["mac"])}'
        f'{_etiket_baglantilari(y["etiketler"], onek)}'
        f'<span class="sure">{y["okuma"]} dk okuma</span></div>'
        "</div></li>")


def menu_html(kok: str, site: dict[str, Any], aktif: str) -> str:
    """Ana sayfa ve günlük sayfalarının üst menüsü.

    `kok` sayfanın site köküne göre yoludur ("" ya da "../"); `aktif` o anki bölümün
    anahtarıdır ("gunluk" ya da "").
    """
    ogeler = (("gunluk", "Günlük", f"{kok}blog/index.html", False),
              ("analiz", "Üçlük Devrimi", f"{kok}{site['analiz_sayfa']}", False),
              ("fantezi", "Fantezi", f"{kok}{site['fantezi_url']}", False),
              ("alt_ust", "Alt/Üst", f"{kok}{site['alt_ust_url']}", False))
    parca = []
    for anahtar, ad, href, dis in ogeler:
        siniflar = [s for s, var in (("dis", dis), ("aktif", anahtar == aktif)) if var]
        sinif = " ".join(siniflar)
        oznitelik = (f' class="{sinif}"' if sinif else "") + (
            ' aria-current="page"' if anahtar == aktif else "") + (' rel="noopener"' if dis else "")
        ok = ' <span class="ok" aria-hidden="true">↗</span>' if dis else ""
        parca.append(f'<a href="{_e(href)}"{oznitelik}>{_e(ad)}{ok}</a>')
    return "".join(parca)


def ana_sayfa_icerigi(yazilar: list[dict[str, Any]], ana: dict[str, Any]) -> str:
    """Kök ana sayfanın gövdesi: giriş, proje kartları ve günlükten en yeni `son_yazi` not."""
    projeler = ana["projeler"]
    parca = ['<header class="blog-bas">',
             f'<span class="ust-etiket">{_e(ana["ust_etiket"])}</span>',
             '<h1>NBA\'e <span class="vurgu">veriyle</span> bakmak</h1>',
             f'<p class="giris">{_e(ana["alt_baslik"])}</p>',
             "</header>",
             '<section class="bolum" aria-labelledby="projeler-baslik">',
             '<h2 class="ay-baslik" id="projeler-baslik">Projeler'
             f'<span>{len(projeler)} proje</span></h2>',
             '<div class="projeler">']
    for i, p in enumerate(projeler):
        dis = bool(p.get("dis", False))
        parca.append(
            f'<a class="proje-kart{" dis" if dis else ""}" style="--i:{i}" '
            f'href="{_e(str(p["url"]))}"' + (' rel="noopener"' if dis else "") + ">"
            f'<span class="proje-etiket">{_e(p["etiket"])}</span>'
            f'<h3>{_e(p["ad"])}</h3>'
            f'<p>{_e(p["aciklama"])}</p>'
            f'<span class="proje-git">{"Siteye git ↗" if dis else "Aç →"}</span></a>')
    parca += ["</div></section>",
              '<section class="bolum" aria-labelledby="notlar-baslik">',
              '<h2 class="ay-baslik" id="notlar-baslik">Günlükten son notlar'
              '<span><a href="blog/index.html">Tümü →</a></span></h2>']
    son = yazilar[:int(ana["son_yazi"])]
    if son:
        parca.append('<ol class="yazilar">'
                     + "".join(_yazi_karti(y, i, "blog/") for i, y in enumerate(son)) + "</ol>")
    else:
        parca.append('<div class="bos"><span class="top" aria-hidden="true"></span>'
                     '<h2>Henüz yazı yok</h2><p>İlk not yakında '
                     '<a href="blog/index.html">günlükte</a>.</p></div>')
    parca.append("</section>")
    return "\n".join(parca)


def yazi_icerigi(yazi: dict[str, Any], onceki: dict[str, Any] | None,
                 sonraki: dict[str, Any] | None) -> str:
    """Tek yazı sayfasının gövdesi. `onceki` daha eski, `sonraki` daha yeni yazıdır."""
    y = yazi
    parca = ['<article class="yazi">', '<a class="geri" href="index.html">← Günlük</a>']
    if y["taslak"]:
        parca.append('<p class="taslak-serit">Taslak · bu sayfa yayınlanmaz</p>')
    parca += ['<header class="yazi-bas">', _tarih_damgasi(y["tarih"], buyuk=True),
              '<div class="yazi-bas-metin">',
              f'<p class="tarih-satir">{tarih_yazisi(y["tarih"])} · {y["okuma"]} dk okuma</p>',
              f'<h1>{_e(y["baslik"])}</h1>',
              f'<div class="meta">{_mac_cipi(y["mac"])}'
              f'{_etiket_baglantilari(y["etiketler"], "")}</div>',
              "</div></header>"]
    if y["kapak"]:
        parca.append(f'<figure class="kapak"><img src="{_e(y["kapak"])}" alt="" '
                     'decoding="async"></figure>')
    parca.append(f'<div class="metin">{y["govde_html"]}</div>')
    parca.append('<nav class="komsu" aria-label="Diğer yazılar">')
    komsular = ((onceki, "← Önceki not", "onceki"), (sonraki, "Sonraki not →", "sonraki"))
    for komsu, yon, sinif in komsular:
        if komsu:
            parca.append(f'<a class="{sinif}" href="{komsu["slug"]}.html"><span>{yon}</span>'
                         f'<b>{_e(komsu["baslik"])}</b></a>')
        else:
            parca.append(f'<span class="{sinif} bos-komsu" aria-hidden="true"></span>')
    parca.append("</nav></article>")
    return "\n".join(parca)


def sayfa_doldur(sablon: str, degerler: dict[str, str]) -> str:
    """Şablondaki alanları doldurur. İçerik en son yerleştirilir; böylece yazı metninde geçen
    `__X__` benzeri ifadeler şablon alanı sanılmaz. Eksik alan ValueError'dır."""
    eksik = [a for a in SABLON_ALANLARI if a not in sablon]
    if eksik:
        raise ValueError(f"Blog şablonunda alan yok: {', '.join(eksik)}")
    icerik = degerler["__ICERIK__"]
    for alan in SABLON_ALANLARI:
        if alan != "__ICERIK__":
            sablon = sablon.replace(alan, degerler[alan])
    return sablon.replace("__ICERIK__", icerik)


# --- Üretim -----------------------------------------------------------------------------------

def blog_olustur(yazi_dizini: Path, cikti_dizini: Path, ayar: dict[str, Any],
                 taslaklar: bool = False, sablon_yolu: Path = SABLON_YOLU) -> list[Path]:
    """Günlük sayfalarını yazar ve yollarını döndürür.

    `cikti_dizini/index.html` ve her yazı için `cikti_dizini/<slug>.html`. Bu çalışmada
    üretilmeyen eski `.html` dosyaları silinir (görseller gibi diğer dosyalara dokunulmaz).
    """
    sablon = sablon_yolu.read_text(encoding="utf-8")
    yazilar = yazilari_topla(yazi_dizini, ayar, taslaklar)
    cikti_dizini.mkdir(parents=True, exist_ok=True)
    tum = ayarlari_yukle()
    blog_baslik = _e(ayar["baslik"])
    ortak = {"__KOK__": "../", "__SITE_BASLIK__": _e(tum["ana_sayfa"]["baslik"]),
             "__MENU__": menu_html("../", tum["site"], "gunluk"),
             "__ALTBILGI__": (f"<span>{blog_baslik} · kişisel notlar; analiz sayfasındaki veriye "
                              "dayalı denetimler bu yazılara uygulanmaz.</span>"
                              '<a href="../index.html">Ana sayfaya dön</a>')}
    sayfalar: dict[str, str] = {
        "index.html": sayfa_doldur(sablon, {
            **ortak, "__SAYFA_BASLIK__": blog_baslik, "__ACIKLAMA__": _e(ayar["alt_baslik"]),
            "__GOVDE_SINIF__": "liste", "__ICERIK__": liste_icerigi(yazilar, ayar)}),
    }
    for i, y in enumerate(yazilar):
        sonraki = yazilar[i - 1] if i > 0 else None
        onceki = yazilar[i + 1] if i + 1 < len(yazilar) else None
        sayfalar[f'{y["slug"]}.html'] = sayfa_doldur(sablon, {
            **ortak, "__SAYFA_BASLIK__": f'{_e(y["baslik"])} · {blog_baslik}',
            "__ACIKLAMA__": _e(y["ozet"] or ayar["alt_baslik"]),
            "__GOVDE_SINIF__": "yazi-sayfa", "__ICERIK__": yazi_icerigi(y, onceki, sonraki)})
    for eski in cikti_dizini.glob("*.html"):
        if eski.name not in sayfalar:
            eski.unlink()
    yollar = []
    for ad, icerik in sayfalar.items():
        yol = cikti_dizini / ad
        yol.write_text(icerik, encoding="utf-8", newline="\n")
        yollar.append(yol)
    LOG.info("Günlük yazıldı: %d yazı%s", len(yazilar), " (taslaklar dahil)" if taslaklar else "")
    return yollar


def ana_sayfa_olustur(yazi_dizini: Path, cikti_yolu: Path, ayar: dict[str, Any],
                      sablon_yolu: Path = SABLON_YOLU) -> Path:
    """Sitenin kök ana sayfasını (blog düzeninde proje kartları + son notlar) yazar.

    `ayar` tüm ayar sözlüğüdür (`site`, `blog`, `ana_sayfa`). Taslaklar ana sayfada gösterilmez.
    """
    sablon = sablon_yolu.read_text(encoding="utf-8")
    ana = ayar["ana_sayfa"]
    yazilar = yazilari_topla(yazi_dizini, ayar["blog"])
    baslik = _e(ana["baslik"])
    icerik = sayfa_doldur(sablon, {
        "__SAYFA_BASLIK__": baslik, "__ACIKLAMA__": _e(ana["alt_baslik"]), "__KOK__": "",
        "__GOVDE_SINIF__": "ana", "__SITE_BASLIK__": baslik,
        "__MENU__": menu_html("", ayar["site"], ""),
        "__ALTBILGI__": (f"<span>{baslik} · analiz, fantezi, tahmin oyunu ve günlük.</span>"
                         '<a href="blog/index.html">Günlüğe git</a>'),
        "__ICERIK__": ana_sayfa_icerigi(yazilar, ana)})
    cikti_yolu.parent.mkdir(parents=True, exist_ok=True)
    cikti_yolu.write_text(icerik, encoding="utf-8", newline="\n")
    LOG.info("Ana sayfa yazıldı: %d proje, %d yazı", len(ana["projeler"]),
             min(len(yazilar), int(ana["son_yazi"])))
    return cikti_yolu


def main(argumanlar: list[str] | None = None) -> None:
    """`site/blog/` sayfalarını ve kök ana sayfayı üretir. `--taslaklar` taslakları günlükte
    de yayınlar (yalnızca yerel önizleme için; ardından `make site` taslaksız hâle döndürür)."""
    tum = ayarlari_yukle()
    ayar = tum["blog"]
    ayristirici = argparse.ArgumentParser(description=__doc__)
    ayristirici.add_argument("--taslaklar", action="store_true")
    ayristirici.add_argument("--dizin", type=Path, default=KOK_DIZIN / ayar["dizin"])
    secenek = ayristirici.parse_args(argumanlar)
    blog_olustur(secenek.dizin, CIKTI_DIZIN, ayar, secenek.taslaklar)
    ana_sayfa_olustur(secenek.dizin, ANA_SAYFA_YOLU, tum)


if __name__ == "__main__":
    loglama_kur()
    main()
