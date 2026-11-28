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
    kose_yuksekligi,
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
