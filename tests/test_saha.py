"""Şut bölgesi (saha ısı haritası) tablosu testleri — elle hesaplanabilir sentetik veri."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.saha import (
    BOLGELER,
    bolge_bul,
    bolge_donem_tablosu,
    bolge_sezon_tablosu,
    harita_oyunculari,
    karsilastirma_donemleri,
    kose_yuksekligi,
    oyuncu_bolge_tablosu,
    sut_hazirla,
    sut_ornekle,
)


def _ham(yil: int, cift: dict[str, tuple[int, int]]) -> pd.DataFrame:
    """İki takımlı ham tablo: her bölgede (FGM, FGA) iki takıma eşit bölünür."""
    satirlar = []
    for takim in (1, 2):
        for bolge, (fgm, fga) in cift.items():
            satirlar.append(
                {"SEZON_YIL": yil, "TEAM_ID": takim, "BOLGE": bolge, "FGM": fgm, "FGA": fga}
            )
    return pd.DataFrame(satirlar)


ORNEK = {
    "POTA_ALTI": (30, 50), "BOYALI": (10, 25), "ORTA": (16, 40),
    "SOL_KOSE3": (4, 10), "SAG_KOSE3": (5, 10), "KAVIS3": (21, 60), "GERI_SAHA": (0, 5),
}


def test_takimlar_toplanir_koseler_birlesir() -> None:
    """Takımlar toplanır; sol ve sağ köşe KOSE3'te birleşir; geri saha tabloya girmez."""
    t = bolge_sezon_tablosu(_ham(2000, ORNEK)).set_index("BOLGE")
    assert list(t.index) == BOLGELER
    assert t.loc["POTA_ALTI", "FGA"] == 100
    assert t.loc["KOSE3", "FGA"] == 40 and t.loc["KOSE3", "FGM"] == 18
    assert "GERI_SAHA" not in t.index


def test_paylar_isabet_ve_sut_basi() -> None:
    """Pay 5 bölgenin toplamına göre, şut başına sayı isabet x bölge değeri."""
    t = bolge_sezon_tablosu(_ham(2000, ORNEK)).set_index("BOLGE")
    toplam = 2 * (50 + 25 + 40 + 10 + 10 + 60)
    assert t["FGA_PAYI"].sum() == pytest.approx(1.0)
    assert t.loc["ORTA", "FGA_PAYI"] == pytest.approx(80 / toplam)
    assert t.loc["ORTA", "FG_PCT"] == pytest.approx(0.4)
    assert t.loc["ORTA", "SUT_BASI"] == pytest.approx(0.8)
    assert t.loc["KAVIS3", "SUT_BASI"] == pytest.approx(3 * 42 / 120)


def test_fga_sifirsa_nan() -> None:
    """Hiç şut atılmayan bölgede isabet ve şut başına sayı NaN olur, inf olmaz."""
    ornek = dict(ORNEK, BOYALI=(0, 0))
    t = bolge_sezon_tablosu(_ham(2000, ornek)).set_index("BOLGE")
    assert pd.isna(t.loc["BOYALI", "FG_PCT"]) and pd.isna(t.loc["BOYALI", "SUT_BASI"])


def test_donemler_toplamlardan_hesaplanir() -> None:
    """Dönem oranları yıllık oranların ortalaması değil, dönem toplamlarından gelir."""
    ham = pd.concat([
        _ham(2000, ORNEK),
        _ham(2001, dict(ORNEK, ORTA=(10, 10))),
        _ham(2002, ORNEK),
    ])
    d = bolge_donem_tablosu(bolge_sezon_tablosu(ham), donem_uzunluk=2)
    assert d["DONEM"].unique().tolist() == ["2000-2001", "2002"]
    orta = d[(d.DONEM == "2000-2001") & (d.BOLGE == "ORTA")].iloc[0]
    assert orta.FGA == 80 + 20 and orta.FGM == 32 + 20
    assert orta.FG_PCT == pytest.approx(52 / 100)
    for _, grup in d.groupby("DONEM"):
        assert grup["FGA_PAYI"].sum() == pytest.approx(1.0)


def test_girdi_degismez() -> None:
    """Fonksiyonlar girdiyi değiştirmez."""
    ham = _ham(2000, ORNEK)
    kopya = ham.copy()
    bolge_sezon_tablosu(ham)
    pd.testing.assert_frame_equal(ham, kopya)


def test_saha_bolgeleri_geometrisi() -> None:
    """Bilinen noktalar doğru bölgeye düşer; tüm bölgeler haritada temsil edilir."""
    noktalar = {
        (25, 5.25): "POTA_ALTI", (25, 15): "BOYALI", (25, 25): "ORTA", (10, 10): "ORTA",
        (1.5, 5): "KOSE3", (48.5, 5): "KOSE3", (25, 35): "KAVIS3", (2, 30): "KAVIS3",
    }
    for (x, y), beklenen in noktalar.items():
        assert bolge_bul(np.array([x]), np.array([y]))[0] == beklenen, (x, y)
    assert 14.0 < kose_yuksekligi() < 14.5
    xx, yy = np.meshgrid(np.arange(0, 50, 0.5), np.arange(0, 47, 0.5))
    assert set(np.unique(bolge_bul(xx, yy))) == set(BOLGELER)



def _sutlar() -> pd.DataFrame:
    """İki oyuncunun elle sayılabilir şutları."""
    return pd.DataFrame({
        "PLAYER_ID": [1, 1, 1, 1, 2, 2],
        "PLAYER_NAME": ["A", "A", "A", "A", "B", "B"],
        "SEZON_YIL": [2000, 2000, 2006, 2006, 2006, 2006],
        "LOC_X": [0, -230, 100, 0, 0, 10],
        "LOC_Y": [0, 10, 150, 600, 0, -5],
        "SHOT_MADE_FLAG": [1, 0, 1, 0, 1, 1],
        "SHOT_ZONE_BASIC": ["Restricted Area", "Left Corner 3", "Mid-Range", "Backcourt",
                            "Restricted Area", "Restricted Area"],
        "SHOT_TYPE": ["2PT", "3PT", "2PT", "3PT", "2PT", "2PT"],
    })


def test_sut_hazirla_koordinat_bolge_donem() -> None:
    """LOC (feet × 10, pota merkezli) saha feet'ine çevrilir; bölge ve dönem eklenir."""
    d = sut_hazirla(_sutlar(), 5, 2000, 2025)
    assert d.loc[0, "X"] == 25 and d.loc[0, "Y"] == 5.25
    assert d.loc[1, "X"] == 2 and d.loc[1, "BOLGE"] == "KOSE3"
    assert d.loc[3, "BOLGE"] == "GERI_SAHA"
    assert d["DONEM"].tolist() == ["2000-2004", "2000-2004", "2005-2009", "2005-2009",
                                   "2005-2009", "2005-2009"]


def test_oyuncu_bolge_tablosu() -> None:
    """Oyuncu-dönem başına beş bölge; paylar 1'e toplanır; "Tümü" satırı; geri saha yok."""
    t = oyuncu_bolge_tablosu(sut_hazirla(_sutlar(), 5, 2000, 2025))
    a = t[(t.PLAYER_ID == 1) & (t.DONEM == "Tümü")].set_index("BOLGE")
    assert list(a.index) == BOLGELER
    assert a["FGA"].sum() == 3 and a.loc["ORTA", "FGM"] == 1
    assert a.loc["BOYALI", "FGA"] == 0 and pd.isna(a.loc["BOYALI", "FG_PCT"])
    for _, g in t.groupby(["PLAYER_ID", "DONEM"]):
        assert g["FGA_PAYI"].sum() == pytest.approx(1.0)
    b = t[(t.PLAYER_ID == 2) & (t.DONEM == "2005-2009")].set_index("BOLGE")
    assert b.loc["POTA_ALTI", "FGA_PAYI"] == 1.0


def test_sut_ornekle_sinir_ve_tekrar_uretilebilirlik() -> None:
    """Oyuncu-dönem başına en çok n şut; geri saha dışarıda; aynı tohumla aynı örnek."""
    d = sut_hazirla(_sutlar(), 5, 2000, 2025)
    o1, o2 = sut_ornekle(d, 1, 42), sut_ornekle(d, 1, 42)
    pd.testing.assert_frame_equal(o1, o2)
    assert o1.groupby(["PLAYER_ID", "DONEM"]).size().max() == 1
    assert (o1["Y"] <= 47).all()


def test_harita_oyunculari_toplam_ucluge_gore() -> None:
    """Oyuncular Σ FG3A × GP'ye göre sıralanır; ad son sezondan gelir."""
    df = pd.DataFrame({
        "PLAYER_ID": [1, 1, 2, 3], "PLAYER_NAME": ["A", "A2", "B", "C"],
        "SEZON_YIL": [2000, 2001, 2000, 2000], "FG3A": [2.0, 2.0, 5.0, 1.0], "GP": [50, 50, 30, 10],
    })
    t = harita_oyunculari(df, 2)
    assert t["PLAYER_ID"].tolist() == [1, 2]
    assert t.loc[0, "PLAYER_NAME"] == "A2" and t.loc[0, "FG3A_TOPLAM"] == 200


def test_karsilastirma_donemleri_az_sutlu_donemi_atlar() -> None:
    """İlk/son dönem en az min_sut şutlu dönemlerden seçilir; iki dönem yoksa None."""
    t = pd.DataFrame({
        "PLAYER_ID": [1] * 4 + [2, 2],
        "DONEM": ["2000-2004", "2005-2009", "2010-2014", "Tümü", "2000-2004", "2025"],
        "FGA": [500, 400, 20, 920, 500, 10],
    })
    assert karsilastirma_donemleri(t, 1, 300) == ("2000-2004", "2005-2009")
    assert karsilastirma_donemleri(t, 2, 300) is None


def test_mesafe_sezon_tablosu_uzak_dilimler_birlesir() -> None:
    """30 ft ve ötesi tek dilimde; paylar sezon içinde 1'e toplanır; sıra MESAFELER."""
    from src.saha import mesafe_sezon_tablosu

    ham = pd.DataFrame({
        "SEZON_YIL": [2000] * 4 + [2001] * 2, "TEAM_ID": [1, 1, 1, 2, 1, 1],
        "MESAFE": ["0-4", "30-34", "40+", "0-4", "25-29", "0-4"],
        "FGM": [30, 1, 0, 20, 10, 40], "FGA": [50, 4, 6, 40, 30, 70],
    })
    t = mesafe_sezon_tablosu(ham)
    y0 = t[t.SEZON_YIL == 2000].set_index("MESAFE")
    assert list(y0.index) == ["0-4", "30+"]
    assert y0.loc["30+", "FGA"] == 10 and y0.loc["0-4", "FGA"] == 90
    assert y0["FGA_PAYI"].sum() == pytest.approx(1.0)
    assert y0.loc["0-4", "FG_PCT"] == pytest.approx(50 / 90)
    assert list(t[t.SEZON_YIL == 2001]["MESAFE"]) == ["0-4", "25-29"]


def _iki_sezon_bolge(p_orta_son: float) -> pd.DataFrame:
    """İki sezonluk sezon × bölge tablosu (yalnızca ikilik bölgeleri yeterli)."""
    fga = {2000: {"POTA_ALTI": 300, "BOYALI": 200, "ORTA": 500},
           2025: {"POTA_ALTI": 500, "BOYALI": 300, "ORTA": 200}}
    isabet = {2000: {"POTA_ALTI": 0.6, "BOYALI": 0.4, "ORTA": 0.4},
              2025: {"POTA_ALTI": 0.6, "BOYALI": 0.4, "ORTA": p_orta_son}}
    return pd.DataFrame([
        {"SEZON_YIL": y, "BOLGE": b, "FGA": fga[y][b], "FGM": fga[y][b] * isabet[y][b]}
        for y in (2000, 2025) for b in ("POTA_ALTI", "BOYALI", "ORTA")
    ])


def test_iki_sayilik_ayristirma_saf_bilesim() -> None:
    """Bölge isabetleri değişmezse tüm fark bileşimden gelir."""
    from src.saha import iki_sayilik_ayristirma

    a = iki_sayilik_ayristirma(_iki_sezon_bolge(0.4), 2000, 2025)
    assert a["fg2_ilk"] == pytest.approx(0.3 * 0.6 + 0.2 * 0.4 + 0.5 * 0.4)
    assert a["fg2_son"] == pytest.approx(0.5 * 0.6 + 0.3 * 0.4 + 0.2 * 0.4)
    assert a["isabet"] == pytest.approx(0.0)
    assert a["bilesim"] == pytest.approx(a["fark"])
    assert a["bilesim_payi"] == pytest.approx(1.0)


def test_iki_sayilik_ayristirma_toplam_tam() -> None:
    """İsabet de değişince bileşim + isabet = fark (artık terim yok); bölge katkıları toplanır."""
    from src.saha import iki_sayilik_ayristirma

    a = iki_sayilik_ayristirma(_iki_sezon_bolge(0.45), 2000, 2025)
    assert a["bilesim"] + a["isabet"] == pytest.approx(a["fark"])
    assert sum(b["bilesim"] + b["isabet"] for b in a["bolgeler"]) == pytest.approx(a["fark"])
    orta = next(b for b in a["bolgeler"] if b["kod"] == "ORTA")
    assert orta["isabet"] == pytest.approx((0.5 + 0.2) / 2 * 0.05)


def _oyuncu_bolge_ham() -> pd.DataFrame:
    """Üç oyuncu-sezon; oyuncu 1'in iki takım satırı var (toplanmalı)."""
    satirlar = []
    for pid, takim, orta, kavis in ((1, 10, 100, 50), (1, 11, 50, 50), (2, 12, 20, 200),
                                    (3, 13, 80, 0)):
        for bolge, fga in (("POTA_ALTI", 100), ("ORTA", orta), ("SOL_KOSE3", 10),
                           ("SAG_KOSE3", 10), ("KAVIS3", kavis), ("GERI_SAHA", 3)):
            satirlar.append({"PLAYER_ID": pid, "SEZON_YIL": 2000, "TEAM_ID": takim,
                             "BOLGE": bolge, "FGM": fga // 2, "FGA": fga})
    return pd.DataFrame(satirlar)


def test_oyuncu_bolge_sezon_tablosu() -> None:
    """Filtrelenen oyuncu-sezonlar kalır; takım satırları toplanır; köşeler birleşir."""
    from src.saha import oyuncu_bolge_sezon_tablosu

    oyuncular = pd.DataFrame({"PLAYER_ID": [1, 2], "SEZON_YIL": [2000, 2000], "GP": [50, 40]})
    t = oyuncu_bolge_sezon_tablosu(_oyuncu_bolge_ham(), oyuncular).set_index("PLAYER_ID")
    assert list(t.index) == [1, 2]
    assert t.loc[1, "FGA_ORTA"] == 150 and t.loc[1, "FGA_KOSE3"] == 40
    assert t.loc[1, "FGA_TOPLAM"] == 200 + 150 + 40 + 100
    assert t.loc[2, "PAY_KAVIS3"] == pytest.approx(200 / (100 + 20 + 20 + 200))


def test_orta_mesafe_sayilari_yuvarlama() -> None:
    """Maç başı deneme 1 ondalığa yuvarlanıp eşikle karşılaştırılır (2,96 → 3,0 sayılır)."""
    from src.saha import orta_mesafe_sayilari

    ob = pd.DataFrame({"SEZON_YIL": [2000, 2000, 2000], "GP": [50, 50, 50],
                       "FGA_ORTA": [148, 140, 300], "PAY_ORTA": [0.3, 0.2, 0.5]})
    s = orta_mesafe_sayilari(ob, 3).set_index("SEZON_YIL")
    assert s.loc[2000, "ORTA_OYUNCU"] == 2
    assert s.loc[2000, "ORTA_PAY_MEDYAN"] == pytest.approx(0.3)


def test_grup_orta_payi() -> None:
    """Grup × dönem orta payı toplamlardan; dönem sütunları kronolojik."""
    from src.saha import grup_orta_payi

    ob = pd.DataFrame({"PLAYER_ID": [1, 1, 2], "SEZON_YIL": [2000, 2010, 2010],
                       "FGA_ORTA": [50, 20, 30], "FGA_TOPLAM": [100, 100, 50]})
    gruplar = pd.DataFrame({"PLAYER_ID": [1, 1, 2], "SEZON_YIL": [2000, 2010, 2010],
                            "GRUP": ["A", "A", "A"]})
    p = grup_orta_payi(ob, gruplar, 5, 2000, 2010)
    assert list(p.columns) == ["2000-2004", "2010"]
    assert p.loc["A", "2000-2004"] == pytest.approx(0.5)
    assert p.loc["A", "2010"] == pytest.approx(50 / 150)


def test_donem_etiketi_erken_yillar_tek_donem() -> None:
    """`ilk`'ten önceki yıllar tek bir erken dönemde toplanır; ana aralık etiketleri değişmez."""
    from src.saha import donem_etiketi

    yillar = pd.Series([1997, 1999, 2000, 2004, 2005, 2025])
    assert donem_etiketi(yillar, 5, 2000, 2025).tolist() == [
        "1997-1999", "1997-1999", "2000-2004", "2000-2004", "2005-2009", "2025"]
    assert donem_etiketi(pd.Series([1999, 2001]), 5, 2000, 2025).tolist() == ["1999", "2000-2004"]
