"""Lig sezon tablosu testleri (elle hesaplanabilir sentetik veri)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.lig import hucum_karsilastirma, lig_sezon_tablosu, takim_lig_tablosu, toplam_karsilastirma


def _iki_oyuncu(yil: int = 2000) -> pd.DataFrame:
    return pd.DataFrame({
        "SEZON_YIL": [yil, yil], "GP": [10, 20],
        "FGA": [10.0, 5.0], "FGM": [5.0, 2.0], "FG3A": [2.0, 1.0], "FG3M": [1.0, 0.0],
        "FTA": [4.0, 0.0], "FTM": [3.0, 0.0], "OREB": [1.0, 1.0], "TOV": [2.0, 1.0],
        "PTS": [14.0, 4.0],
    })


def test_toplamlar_mac_basi_carpi_gp() -> None:
    """Toplamlar maç başı değer x GP ile hesaplanır, oranlar bunlardan türetilir."""
    t = lig_sezon_tablosu(_iki_oyuncu()).iloc[0]
    assert t.FGA == 200 and t.FG3A == 40 and t.PTS == 220
    assert t.PAR3 == pytest.approx(0.2)
    assert t.HUCUM == pytest.approx(200 - 30 + 40 + 0.44 * 40)
    assert t.FG2_PCT == pytest.approx((90 - 10) / 160)
    assert t.SUT_BASI == pytest.approx((2 * 80 + 3 * 10) / 200)
    assert t.TS_PCT == pytest.approx(220 / (2 * (200 + 0.44 * 40)))


def test_girdi_degismez() -> None:
    """Girdi DataFrame değiştirilmez."""
    df = _iki_oyuncu()
    kopya = df.copy()
    lig_sezon_tablosu(df)
    pd.testing.assert_frame_equal(df, kopya)


def test_sezonlar_sirali() -> None:
    """Sezon başına bir satır, SEZON_YIL artan."""
    df = pd.concat([_iki_oyuncu(2005), _iki_oyuncu(2001)], ignore_index=True)
    t = lig_sezon_tablosu(df)
    assert list(t.SEZON_YIL) == [2001, 2005]


def _takimlar() -> pd.DataFrame:
    """İki sezon, iki takım; 1981'de bir takımın deneme kaydı yok (API'deki gibi NaN)."""
    return pd.DataFrame({
        "SEZON_YIL": [1981, 1981, 1990, 1990], "TEAM_ID": [1, 2, 1, 2], "GP": [82, 82, 82, 82],
        "FGA": [np.nan, 7000.0, 7000.0, 7000.0], "FGM": [3500, 3400, 3300, 3200],
        "FG3A": [np.nan, 100.0, 300.0, 500.0], "FG3M": [20, 30, 100, 180],
        "FTA": [2000, 2000, 2000, 2000], "FTM": [1500, 1500, 1500, 1500],
        "OREB": [1000, 1000, 1000, 1000], "TOV": [1300, 1300, 1300, 1300],
        "PTS": [8600, 8400, 8400, 8460],
    })


def test_takim_lig_tablosu_tam_toplam_ve_tempo() -> None:
    """Takım toplamları toplanır; tempo takım maçı başına hücum, üçlük sayı payı 3 × FG3M / PTS."""
    t = takim_lig_tablosu(_takimlar()).set_index("SEZON_YIL")
    s = t.loc[1990]
    assert s.FGA == 14000 and s.FG3A == 800 and s.TAKIM_SAYISI == 2 and s.TAKIM_MAC == 164
    assert s.PAR3 == pytest.approx(800 / 14000)
    hucum = 14000 - 2000 + 2600 + 0.44 * 4000
    assert s.HUCUM == pytest.approx(hucum)
    assert s.TEMPO == pytest.approx(hucum / 164)
    assert s.UCLUK_SAYI_PAYI == pytest.approx(3 * 280 / 16860)
    assert s.FG3M_MAC == pytest.approx(280 / 164)


def test_takim_lig_tablosu_eksik_denemede_kismi_toplam_yazmaz() -> None:
    """Bir takımın FGA'sı eksikse sezonun FGA/FG3A toplamı ve bunlara dayanan oranlar NaN olur;
    isabet ve sayıya dayanan sütunlar yine hesaplanır."""
    s = takim_lig_tablosu(_takimlar()).set_index("SEZON_YIL").loc[1981]
    assert np.isnan(s.FGA) and np.isnan(s.FG3A) and np.isnan(s.PAR3) and np.isnan(s.TEMPO)
    assert s.FG3M == 50
    assert s.UCLUK_SAYI_PAYI == pytest.approx(150 / 17000)


def test_toplam_karsilastirma_goreli_ve_mutlak_fark() -> None:
    """Sayımlarda göreli, oranlarda mutlak fark; yalnızca ortak sezonlar."""
    takim = takim_lig_tablosu(_takimlar())
    oyuncu = takim.copy()
    oyuncu["FGA"] = oyuncu["FGA"] * 1.01
    oyuncu["PAR3"] = oyuncu["PAR3"] + 0.002
    k = toplam_karsilastirma(oyuncu[oyuncu.SEZON_YIL == 1990], takim).set_index("SEZON_YIL")
    assert list(k.index) == [1990]
    assert k.loc[1990, "FARK_FGA"] == pytest.approx(0.01)
    assert k.loc[1990, "FARK_PAR3"] == pytest.approx(0.002)
    assert k.loc[1990, "FARK_PTS"] == pytest.approx(0.0)


def test_hucum_karsilastirma_resmi_hucumla() -> None:
    """Formül hücumu resmi POSS toplamıyla oranlanır; resmi tempo takım maçı başına POSS."""
    takim = takim_lig_tablosu(_takimlar())
    gelismis = pd.DataFrame({"SEZON_YIL": [1990, 1990], "TEAM_ID": [1, 2], "POSS": [7500, 7500]})
    h = hucum_karsilastirma(takim, gelismis).set_index("SEZON_YIL")
    assert list(h.index) == [1990]
    hucum = 14000 - 2000 + 2600 + 0.44 * 4000
    assert h.loc[1990, "FARK"] == pytest.approx(hucum / 15000 - 1)
    assert h.loc[1990, "TEMPO_RESMI"] == pytest.approx(15000 / 164)
