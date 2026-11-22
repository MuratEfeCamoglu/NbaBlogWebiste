"""Lig sezon tablosu testleri (elle hesaplanabilir sentetik veri)."""

from __future__ import annotations

import pandas as pd
import pytest

from src.lig import lig_sezon_tablosu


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
