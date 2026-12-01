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
