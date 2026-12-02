"""Web sitesi testleri: veri hazırlama, biçimlendirme, yer tutucu denetimi ve üretilen sayfa."""

from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from src import web_sitesi
from src.ayarlar import KOK_DIZIN, ayarlari_yukle

LIG_SERILERI = ["PAR3", "FG3A_100", "TS_PCT", "PTS_100", "SUT_BASI_2", "SUT_BASI_3",
                "FG3_PCT", "FG2_PCT", "TEMPO", "UCLUK_SAYI_PAYI"]
HEDEFLER = ["TS_PCT", "FG2_PCT"]


def _sentetik_girdiler() -> tuple[Any, ...]:
    """`site_verisi` için Görev 6 rapor şemalarına uyan küçük sentetik girdiler."""
    yillar = [2000, 2001, 2002]
    lig = pd.DataFrame({
        "SEZON_YIL": yillar, "PAR3": [0.17, 0.18, 0.20], "FG3A_100": [14.5, 15.0, 16.0],
        "TS_PCT": [0.52, 0.52, 0.53], "PTS_100": [100.0, 101.0, 102.0],
        "SUT_BASI_2": [0.92, 0.93, 0.94], "SUT_BASI_3": [1.06, 1.05, 1.07],
        "FG3_PCT": [0.354, 0.35, 0.357], "FG2_PCT": [0.46, 0.465, 0.47], "FGA": [1.0, 2.0, 3.0],
        "TEMPO": [94.6, 94.0, 94.4], "UCLUK_SAYI_PAYI": [0.15, 0.16, 0.16],
    })
    hacim = pd.DataFrame({"SEZON_YIL": yillar, "ESIK_3": [58, 69, 70], "ESIK_5": [10, 13, 12],
                          "ESIK_8": [0, 1, 0]})
    liderler = pd.DataFrame({"DONEM": ["2000-2004", "2000-2004"], "PLAYER_NAME": ["A", "B"],
                             "FG3A": [6.8, 6.2], "FG3_PCT": [0.40, 0.33], "PLAYER_ID": [5, 6],
                             "SIRA": [1, 2]})
    profil = {"PAR3": 0.03, "FTR": 0.4, "AST_PCT": 0.07, "REB_PCT": 0.15, "BLK_36": 2.0,
              "USG_PCT": 0.16, "N": 10, "ORNEK_OYUNCULAR": "X, Y"}
    tipler = {
        "k": 2, "silhouette": {"2": 0.3, "3": 0.2},
        "profil": [{"TIP": 0, "TIP_ADI": "Klasik uzun", **profil},
                   {"TIP": 1, "TIP_ADI": "3-and-D / spot-up", **profil, "PAR3": 0.5}],
        "paylar": {"yillar": yillar,
                   "seriler": {"Klasik uzun": [0.6, 0.5, 0.4],
                               "3-and-D / spot-up": [0.4, 0.5, 0.6]}},
    }
    m = {"MAE": 0.04, "RMSE": 0.05, "R2": 0.2}
    metrik = {h: {"dogrulama": {"sezon_ortalamasi": m, "ridge": m, "lightgbm": m},
                  "test": {"sezon_ortalamasi": m, "ridge": m, "lightgbm": m},
                  "parametreler": {"num_leaves": 15}, "shap": [["SEZON_YIL", 0.02], ["PAR3", 0.01]],
                  "kismi": [[0.0, 0.50], [0.5, 0.55]], "alarm": False} for h in HEDEFLER}
    karsi = {h: [{"PLAYER_NAME": "A", "SEZON_YIL": 2002, "PAR3": 0.3, "PAR3_YENI": 0.4,
                  "TAHMIN": 0.55, "TAHMIN_YENI": 0.56, "FARK": 0.01}] for h in HEDEFLER}
    return lig, hacim, liderler, tipler, metrik, karsi


def test_site_verisi_anahtarlari() -> None:
    """Sentetik girdilerle tüm anahtarlar var; lig serileri yıl sayısı uzunluğunda; JSON'a döner."""
    veri = web_sitesi.site_verisi(*_sentetik_girdiler())
    assert set(veri) == {"lig", "hacim", "liderler", "tipler", "modeller", "shap", "kismi", "karsi"}
    assert veri["lig"]["yillar"] == [2000, 2001, 2002]
    for seri in LIG_SERILERI:
        assert len(veri["lig"][seri]) == 3
    assert set(veri["modeller"]) == set(HEDEFLER)
    assert set(veri["shap"]) == set(HEDEFLER)
    assert len(veri["hacim"]["yillar"]) == 3
    assert [r["id"] for r in veri["liderler"]] == [5, 6]
    json.dumps(veri, ensure_ascii=False)


def test_bicimler() -> None:
    """Sezon, yüzde ve sezon listesi Türkçe biçimde yazılır."""
    assert web_sitesi._sezon(2000) == "2000-01"
    assert web_sitesi._sezon(2009) == "2009-10"
    assert web_sitesi._sezon(1999) == "1999-00"
    assert web_sitesi._yuzde(0.387) == "%38,7"
    assert web_sitesi._binlik(12810) == "12.810"
    assert web_sitesi._virgul(14.557, 1) == "14,6"
    assert web_sitesi._sezon_listesi([2021, 2022, 2024, 2025]) == (
        "2021-22, 2022-23, 2024-25 ve 2025-26")
    assert web_sitesi._sezon_listesi([2021]) == "2021-22"


def test_sablonu_doldur_artik_yer_tutucu_hata() -> None:
    """Doldurma sonrası `__X__` deseni kalırsa ValueError."""
    with pytest.raises(ValueError, match="__KALAN__"):
        web_sitesi.sablonu_doldur("<p>__A__ __KALAN__</p>", {"__A__": "1"})


def test_sablonu_doldur_sablonda_olmayan_hata() -> None:
    """Şablonda bulunmayan bir yer tutucu verilirse ValueError."""
    with pytest.raises(ValueError, match="__B__"):
        web_sitesi.sablonu_doldur("<p>__A__</p>", {"__A__": "1", "__B__": "2"})


def test_eksik_yer_tutucu_hata(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Şablonda zorunlu bir yer tutucu yoksa site_olustur ValueError verir ve dosya yazmaz."""
    (tmp_path / "sablon.html").write_text("<style></style><p>__PAR3_ILK__</p>", encoding="utf-8")
    monkeypatch.setattr(web_sitesi, "SITE_DIZIN", tmp_path)
    with pytest.raises(ValueError, match="__PAR3_SON__"):
        web_sitesi.site_olustur()
    assert not (tmp_path / "index.html").exists()


def test_anlati_varsayimi_bozulursa_hata() -> None:
    """Sayfa metninin dayandığı bulgu tersine dönerse (ör. SHAP sırası) ValueError."""
    veri = web_sitesi.site_verisi(*_sentetik_girdiler())
    bulgular = {"ilk_yil": 2000, "esik_ust_yil": 2000, "iki_esit_ustun_yillar": [2002]}
    veri["shap"]["TS_PCT"] = [["PAR3", 0.03], ["SEZON_YIL", 0.01]]
    with pytest.raises(ValueError, match="SEZON_YIL"):
        web_sitesi.anlati_kontrol(veri, bulgular)


def test_karsi_oyuncu_sayisi_ortalamayi_saymaz() -> None:
    """Karşı-olgusal oyuncu sayısı "Ortalama oyuncu" satırını saymaz."""
    lig, hacim, liderler, tipler, metrik, karsi = _sentetik_girdiler()
    for h in HEDEFLER:
        karsi[h] = [*karsi[h], {**karsi[h][0], "PLAYER_NAME": "Ortalama oyuncu"}]
    veri = web_sitesi.site_verisi(lig, hacim, liderler, tipler, metrik, karsi)
    assert len(veri["karsi"]) == 2
    assert web_sitesi.karsi_oyuncu_sayisi(veri) == 1


def test_shap_payi() -> None:
    """SEZON_YIL'ın toplam ortalama |SHAP| içindeki payı doğru hesaplanır."""
    veri = web_sitesi.site_verisi(*_sentetik_girdiler())
    assert web_sitesi.shap_payi(veri, "TS_PCT") == pytest.approx(0.02 / 0.03)


def test_anlati_test_rmse_yonu_bozulursa_hata() -> None:
    """Testte RMSE'de LightGBM önde değilse ('RMSE'de LightGBM önde' cümlesi) ValueError."""
    veri = web_sitesi.site_verisi(*_sentetik_girdiler())
    bulgular = {"ilk_yil": 2000, "esik_ust_yil": 2000, "iki_esit_ustun_yillar": [2002]}
    for m in veri["modeller"]["TS_PCT"]:
        if m["anahtar"] == "lightgbm":
            m["test"] = {**m["test"], "RMSE": 0.09}
    with pytest.raises(ValueError, match="RMSE"):
        web_sitesi.anlati_kontrol(veri, bulgular)


class _Ayristirici(HTMLParser):
    """Bölüm kimliklerini ve betik içeriğini toplayan basit HTML ayrıştırıcı."""

    def __init__(self) -> None:
        super().__init__()
        self.kimlikler: set[str] = set()
        self.betikler: list[str] = []
        self._betikte = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for ad, deger in attrs:
            if ad == "id" and deger:
                self.kimlikler.add(deger)
        self._betikte = tag == "script"

    def handle_endtag(self, tag: str) -> None:
        if tag == "script":
            self._betikte = False

    def handle_data(self, data: str) -> None:
        if self._betikte:
            self.betikler.append(data)


@pytest.mark.rapor
def test_site_uretildi() -> None:
    """Üretilen sayfa: yer tutucu yok, başlık ve notebook bağlantısı var, PPG içeriği yok."""
    yol = web_sitesi.site_yolu()
    assert yol.exists()
    html = yol.read_text(encoding="utf-8")
    assert not re.search(r"__[A-Z_]+__", html)
    assert "<title>NBA Üçlük Devrimi</title>" in html
    assert ayarlari_yukle()["site"]["notebook_url"] in html
    assert ayarlari_yukle()["site"]["fantezi_url"] in html
    assert ayarlari_yukle()["site"]["alt_ust_url"] in html
    assert "Sayı Projeksiyonları" not in html
    assert "2026-27" not in html
    assert "büyük kısmı oyuncudan değil" not in html
    assert "neden oldu" not in html
    assert "aritmetiğinden geliyor" not in html
    for komut in ("make kur", "make hepsi"):
        assert komut in html
    ayr = _Ayristirici()
    ayr.feed(html)
    for kimlik in ("acilis", "matematik", "lig", "tarih", "deney", "saha", "oyuncular", "tipler",
                   "model", "karsi", "nasil", "sinirlar"):
        assert kimlik in ayr.kimlikler
    betik = "".join(ayr.betikler)
    eslesme = re.search(r"const VERI = (\{.*?\});\n", betik, re.S)
    assert eslesme
    veri = json.loads(eslesme.group(1))
    assert len(veri["lig"]["yillar"]) == len(veri["lig"]["PAR3"])
    for anahtar in ("tarihce", "deney", "mesafe", "orta", "ayristirma", "foto", "zaman"):
        assert anahtar in veri, anahtar
    assert "{id}" in veri["foto"]
    # Grafikler ana aralıktan önceki sezonları da gösterir (K-046).
    bas = int(ayarlari_yukle()["veri"]["baslangic_yil"])
    for grafik in (veri["hacim"], veri["tipler"], veri["orta"], veri["saha"]):
        assert grafik["yillar"][0] < bas
    assert veri["tarihce"]["yillar"][0] < veri["deney"]["kisa"][0] < bas
    assert veri["mesafe"]["yillar"][0] <= veri["deney"]["kisa"][1]
    zaman = [d["yil"] for d in veri["zaman"]]
    assert zaman == sorted(zaman) and zaman[0] == veri["tarihce"]["yillar"][0]
    # Her harita oyuncusunun noktaları ayrı betik dosyasında (file:// için); sayfada nokta yok.
    assert not list((yol.parent / "oyuncular").glob("*.json"))
    for o in veri["oyuncu_harita"]:
        dosya = yol.parent / "oyuncular" / f"{o['id']}.js"
        govde = re.fullmatch(r"window\.__oyuncuNokta&&window\.__oyuncuNokta\((\d+),(.*)\);\n",
                             dosya.read_text(encoding="utf-8"), re.S)
        assert govde and int(govde.group(1)) == o["id"]
        noktalar = json.loads(govde.group(2))
        assert set(noktalar) == {d["etiket"] for d in o["donemler"]}
        assert all("noktalar" not in d for d in o["donemler"])


def _saha_girdileri() -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """İki sezonluk sentetik bölge tabloları ve buna uyan bulgular."""
    from src.saha import BOLGELER, bolge_donem_tablosu, bolge_sezon_tablosu

    fga = {2000: [30, 15, 38, 4, 13], 2001: [29, 20, 10, 11, 30]}
    fgm = {2000: [18, 6, 15, 2, 5], 2001: [19, 9, 4, 4, 10]}
    ham = pd.DataFrame([
        {"SEZON_YIL": y, "TEAM_ID": 1, "BOLGE": b, "FGM": fgm[y][i], "FGA": fga[y][i]}
        for y in fga for i, b in enumerate(BOLGELER)
    ])
    sezon = bolge_sezon_tablosu(ham)
    donem = bolge_donem_tablosu(sezon, 1)
    pay = sezon.pivot(index="SEZON_YIL", columns="BOLGE", values="FGA_PAYI")
    bulgular = {"bolge_pay_ilk": pay.loc[2000].to_dict(), "bolge_pay_son": pay.loc[2001].to_dict(),
                "orta_ikilik_ilk": 0.46, "orta_ikilik_son": 0.17}
    return sezon, donem, bulgular


def test_saha_verisi_bicimi() -> None:
    """Her sezon ve dönem için 5 bölge × [pay, isabet, şut başına sayı]; eşikler aktarılır."""
    sezon, donem, _ = _saha_girdileri()
    esik = ayarlari_yukle()["saha"]["renk_esikleri"]
    s = web_sitesi.saha_verisi(sezon, donem, esik)
    assert [b["kod"] for b in s["bolgeler"]] == ["POTA_ALTI", "BOYALI", "ORTA", "KOSE3", "KAVIS3"]
    assert s["yillar"] == [2000, 2001] and len(s["sezonlar"]) == 2
    assert [d["etiket"] for d in s["donemler"]] == ["2000", "2001"]
    assert all(len(u) == 3 for blok in s["sezonlar"] for u in blok)
    assert sum(u[0] for u in s["sezonlar"][0]) == pytest.approx(1.0, abs=1e-3)
    assert s["esikler"] == esik
    json.dumps(s, allow_nan=False)


def test_saha_anlati_kontrol() -> None:
    """Tutan cümlelerde ihlal yok; pota altı payı belirgin değişirse ihlal raporlanır."""
    sezon, donem, bulgular = _saha_girdileri()
    s = web_sitesi.saha_verisi(sezon, donem, ayarlari_yukle()["saha"]["renk_esikleri"])
    assert web_sitesi.saha_anlati_kontrol(s, bulgular) == []
    bozuk = dict(bulgular, bolge_pay_son=dict(bulgular["bolge_pay_son"], POTA_ALTI=0.40))
    assert any("pota altı" in i for i in web_sitesi.saha_anlati_kontrol(s, bozuk))
    bozuk = dict(bulgular, orta_ikilik_son=0.5)
    assert any("ikiliklerin" in i for i in web_sitesi.saha_anlati_kontrol(s, bozuk))



def test_oyuncu_haritasi_verisi() -> None:
    """Oyuncu başına dönemler (son öğe "Tümü"), bölge değerleri, lig kıyası ve noktalar."""
    from src.saha import oyuncu_bolge_tablosu, sut_hazirla, sut_ornekle

    sezon, _, _ = _saha_girdileri()
    sut = sut_hazirla(pd.DataFrame({
        "PLAYER_ID": [7] * 4, "PLAYER_NAME": ["A"] * 4, "SEZON_YIL": [2000, 2000, 2001, 2001],
        "LOC_X": [0, 100, -230, 0], "LOC_Y": [0, 150, 10, 250], "SHOT_MADE_FLAG": [1, 0, 1, 0],
        "SHOT_ZONE_BASIC": ["Restricted Area", "Mid-Range", "Left Corner 3", "Above the Break 3"],
        "SHOT_TYPE": ["2PT", "2PT", "3PT", "3PT"],
    }), 1, 2000, 2001)
    ornek = pd.concat([sut_ornekle(sut, 10, 42), sut_ornekle(sut.assign(DONEM="Tümü"), 10, 42)])
    secilen = pd.DataFrame({"PLAYER_ID": [7], "PLAYER_NAME": ["A"], "FG3A_TOPLAM": [2.0],
                            "ILK_YIL": [2000], "SON_YIL": [2001]})
    o = web_sitesi.oyuncu_haritasi_verisi(secilen, oyuncu_bolge_tablosu(sut), ornek, sezon)
    assert [d["etiket"] for d in o[0]["donemler"]] == ["2000", "2001", "Tümü"]
    tumu = o[0]["donemler"][-1]
    assert tumu["n"] == 4 and len(tumu["noktalar"]) == 4 * 3
    assert tumu["noktalar"][:3] == [250, 52, 1]  # 5,25 ft → round(52,5) = 52
    assert sum(u[0] for u in tumu["lig"]) == pytest.approx(1.0, abs=1e-3)
    assert o[0]["donemler"][0]["bolge"][1][1] is None  # boyalı alanda şut yok → isabet None
    json.dumps(o, allow_nan=False)



def test_oyuncu_noktalarini_ayir() -> None:
    """Noktalar ayrı sözlüğe taşınır; özet listede nokta kalmaz, girdi değişmez."""
    girdi = [{"id": 7, "ad": "A", "donemler": [
        {"etiket": "2000", "n": 2, "noktalar": [1, 2, 1]},
        {"etiket": "Tümü", "n": 2, "noktalar": [3, 4, 0]},
    ]}]
    ozet, noktalar = web_sitesi.oyuncu_noktalarini_ayir(girdi)
    assert noktalar == {7: {"2000": [1, 2, 1], "Tümü": [3, 4, 0]}}
    assert all("noktalar" not in d for d in ozet[0]["donemler"])
    assert ozet[0]["donemler"][0]["n"] == 2
    assert "noktalar" in girdi[0]["donemler"][0]


def test_nokta_betigi_bicimi() -> None:
    """Nokta betiği sayfadaki yükleyiciyi kimlik ve JSON gövdeyle çağırır."""
    b = web_sitesi.nokta_betigi(7, {"2000": [1, 2, 1]})
    assert b == 'window.__oyuncuNokta&&window.__oyuncuNokta(7,{"2000":[1,2,1]});\n'


def test_tarihce_verisi_denemesiz_sezonlari_ayirir() -> None:
    """Sayı payı tüm sezonlarda; denemeye dayanan seriler deneme kaydının ilk sezonundan."""
    t = pd.DataFrame({"SEZON_YIL": [1979, 1980, 1981], "UCLUK_SAYI_PAYI": [0.02, 0.01, 0.03],
                      "FGA": [float("nan"), 7000.0, 7100.0], "PAR3": [float("nan"), 0.02, 0.03],
                      "SUT_BASI_2": [float("nan"), 0.98, 0.97],
                      "SUT_BASI_3": [float("nan"), 0.7, 0.75], "TEMPO": [float("nan"), 106, 105],
                      "FG3A_100": [float("nan"), 2.0, 2.5], "TS_PCT": [float("nan"), 0.53, 0.54],
                      "PTS_100": [float("nan"), 102.0, 104.0]})
    v = web_sitesi.tarihce_verisi(t)
    assert v["yillar"] == [1979, 1980, 1981] and v["fga_ilk"] == 1980
    assert v["PAR3"] == [0.02, 0.03] and len(v["USP"]) == 3
    json.dumps(v, allow_nan=False)


def _zaman_girdileri() -> tuple[Any, ...]:
    """`kilometre_taslari` için sentetik bulgular, deney, tarihçe ve orta mesafe sayımı."""
    bulgular = {"tarihce_ilk_yil": 1979, "tarihce_fga_ilk_yil": 1982, "tarihce_ustun_yil": 1989,
                "son_yil": 2025, "orta_ucluk_kesisim_yili": 2012, "par3_ilk": 0.16,
                "par3_son": 0.42, "bolge_pay_ilk": {"ORTA": 0.38}, "bolge_pay_son": {"ORTA": 0.1},
                "ucluk_sayi_payi_son": 0.35}
    deney = {"ilk": 1994, "son": 1996, "kisalma_artan": 27, "kisalma_n": 27,
             "uzama_azalan": 28, "uzama_n": 29,
             "lig": {"PAR3": {"once": 0.11, "kisa_ilk": 0.19, "kisa_son": 0.21, "sonra": 0.16}}}
    tarihce = pd.DataFrame({"SEZON_YIL": [1979, 1982, 1989],
                            "UCLUK_SAYI_PAYI": [0.02, 0.03, 0.08], "FG3_PCT": [0.28, 0.24, 0.33],
                            "SUT_BASI_3": [0.84, 0.71, 0.99], "SUT_BASI_2": [0.98, 0.98, 0.97],
                            "PAR3": [0.02, 0.03, 0.076]})
    orta = pd.DataFrame({"SEZON_YIL": [2012], "UCLUK_OYUNCU": [100], "ORTA_OYUNCU": [90]})
    return bulgular, deney, tarihce, orta


def test_kilometre_taslari() -> None:
    """Duraklar sezona göre sıralı ve metinleri veriden; kesişim yoksa o durak düşer."""
    bulgular, deney, tarihce, orta = _zaman_girdileri()
    z = web_sitesi.kilometre_taslari(bulgular, deney, tarihce, orta, "3", 2000)
    yillar = [d["yil"] for d in z]
    assert yillar == [1979, 1982, 1989, 1994, 1997, 2000, 2012, 2025]
    assert [d["yil"] for d in z if d["tur"] == "deney"] == [1994, 1997]
    assert "27/27" in z[3]["metin"] and "28/29" in z[4]["metin"]
    assert z[3]["sezon"] == "1994-95"
    assert all("nan" not in d["metin"] for d in z)
    json.dumps(z, allow_nan=False)
    kesisimsiz = dict(bulgular, orta_ucluk_kesisim_yili=None)
    assert 2012 not in [d["yil"] for d in web_sitesi.kilometre_taslari(
        kesisimsiz, deney, tarihce, orta, "3", 2000)]


def _genisleme_girdileri() -> tuple[dict[str, Any], ...]:
    """`genisleme_anlati_kontrol` için anlatıyla uyumlu sentetik girdiler."""
    bulgular = {"hucum_fark_min": 0.013, "tov_hep_eksik": True, "pts100_fark_maks": 0.8,
                "tarihce_fga_ilk_yil": 1982, "tarihce_ustun_yil": 1989, "orta_oyuncu_ilk": 128,
                "orta_oyuncu_son": 21, "orta_ucluk_kesisim_yili": 2012}
    deney = {"ilk": 1994, "son": 1996, "lig": {"PAR3": {"once": 0.11, "kisa_ilk": 0.19,
                                                       "kisa_son": 0.21, "sonra": 0.16}},
             "kisalma_artis_sirasi": 1, "uzama_azalis_sirasi": 1, "kisalma_artan": 27,
             "kisalma_n": 27, "uzama_azalan": 28, "uzama_n": 29, "plasebo_min": 0.4,
             "plasebo_maks": 0.87, "bolge_kontrol": {"yil": 1996, "bolge_ucluk": 0.1, "par3": 0.21}}
    ayr = {"bilesim": 0.03, "isabet": 0.06, "bolgeler": [
        {"kod": "POTA_ALTI", "p_ilk": 0.6, "p_son": 0.67},
        {"kod": "BOYALI", "p_ilk": 0.37, "p_son": 0.45}]}
    tarihce = pd.DataFrame({"SEZON_YIL": [1982], "SUT_BASI_2": [0.98], "SUT_BASI_3": [0.71]})
    artis = pd.DataFrame({"SEZON_YIL": [1994, 1997], "PAY": [1.0, 0.03]})
    return bulgular, deney, ayr, tarihce, artis


def test_genisleme_anlati_kontrol() -> None:
    """Uyumlu girdilerde ihlal yok; doğal deney sırası bozulunca ihlal bildirilir."""
    g = _genisleme_girdileri()
    assert web_sitesi.genisleme_anlati_kontrol(*g) == []
    g[1]["uzama_azalis_sirasi"] = 2
    g[2]["bilesim"] = 0.07
    ihlal = web_sitesi.genisleme_anlati_kontrol(*g)
    assert any("en büyük" in i for i in ihlal)
    assert any("bölge içi isabet" in i for i in ihlal)


def test_site_simgesi_dosya() -> None:
    """K-058: Sekme simgesi `data:` adresi değil, site kökünde dosya; Vercel paneli ve tarayıcılar
    `/favicon.ico`'yu doğrudan arar. Üç sitede aynı top (Alt/Üst `public/icon.svg`)."""
    site = KOK_DIZIN / "site"
    for ad in ("favicon.ico", "favicon.svg", "apple-touch-icon.png"):
        assert (site / ad).stat().st_size > 0
    altust = KOK_DIZIN / "projeler" / "altust" / "public" / "icon.svg"
    assert (site / "favicon.svg").read_bytes() == altust.read_bytes()
    for sablon in ("sablon.html", "blog_sablon.html"):
        metin = (site / sablon).read_text(encoding="utf-8")
        assert 'href="/favicon.ico"' in metin and 'href="/favicon.svg"' in metin
        assert 'href="/apple-touch-icon.png"' in metin
        simgeler = re.findall(r'<link rel="(?:icon|apple-touch-icon)"[^>]*>', metin)
        assert len(simgeler) == 3 and not any("data:" in s for s in simgeler)


def test_vercel_yonlendirmeleri() -> None:
    """K-052, K-057: Tek Vercel projesi, kök dizin `site/`; kurallar yalnızca `site/vercel.json`'da
    durur. Fantezi ve Alt/Üst derlemede `site/` altına konur; başka bir siteye istek gitmez."""
    assert not (KOK_DIZIN / "vercel.json").exists()
    site = json.loads((KOK_DIZIN / "site" / "vercel.json").read_text(encoding="utf-8"))
    # Depo kökündeki requirements.txt Vercel'in Python uygulaması aramasına yol açmasın (K-055).
    assert site["framework"] is None
    assert site["installCommand"] == ""
    assert site["buildCommand"] == "bash ../scripts/vercel_derle.sh"
    betik = (KOK_DIZIN / "scripts" / "vercel_derle.sh").read_text(encoding="utf-8")
    assert "projeler/fantezi/output/site" in betik and "projeler/altust/dist/altust" in betik
    # Derleme, kopyalanan iki klasörden biri değişince de çalışmalı.
    for klasor in ("../scripts", "../projeler/fantezi/output/site", "../projeler/altust"):
        assert klasor in site["ignoreCommand"]
    # Hiçbir kural başka bir alan adına gitmez (K-050'deki proxy kalktı).
    for kural in site["rewrites"] + site["redirects"]:
        assert "://" not in kural["destination"]
    # Alt/Üst'ün Vite'ta derlenen her sayfası temiz adresinden açılır.
    vite = (KOK_DIZIN / "projeler" / "altust" / "vite.config.ts").read_text(encoding="utf-8")
    sayfalar = re.findall(r'root\("\./([a-z-]+)\.html"\)', vite)
    assert "index" in sayfalar
    yeniden = {k["source"]: k["destination"] for k in site["rewrites"]}
    assert yeniden["/altust"] == "/altust/index.html"
    for sayfa in set(sayfalar) - {"index"}:
        assert yeniden[f"/altust/{sayfa}"] == f"/altust/{sayfa}.html"
    yonlenen = {k["source"] for k in site["redirects"]}
    # Fantezi göreli yollar kullanır; sondaki eğik çizgi Alt/Üst'te kaldırılır (K-050, K-054).
    assert {"/fantezi", "/fantezi/", "/altust/"} <= yonlenen
