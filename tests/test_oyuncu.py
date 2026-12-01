"""oyuncu.py testleri."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.oyuncu import donem_liderleri, filtrele, hacim_esikleri, oyuncu_oznitelikleri


def test_par3_ftr_fg2() -> None:
    """PAR3, FTR ve FG2_PCT doğru hesaplanır."""
    df = pd.DataFrame(
        {
            "FGA": [10.0],
            "FG3A": [4.0],
            "FGM": [5.0],
            "FG3M": [2.0],
            "FTA": [5.0],
            "BLK": [1.0],
            "MIN": [36.0],
        }
    )
    o = oyuncu_oznitelikleri(df)
    assert o.PAR3.iloc[0] == 0.4
    assert o.FTR.iloc[0] == 0.5
    assert o.FG2_PCT.iloc[0] == 0.5
    assert o.BLK_36.iloc[0] == 1.0
    assert "PAR3" not in df.columns


def test_payda_sifir_nan() -> None:
    """Sıfır paydalar NaN verir, inf üretilmez."""
    df = pd.DataFrame(
        {
            "FGA": [0.0, 4.0],
            "FG3A": [0.0, 4.0],
            "FGM": [0.0, 2.0],
            "FG3M": [0.0, 2.0],
            "FTA": [0.0, 1.0],
            "BLK": [0.0, 0.0],
            "MIN": [0.0, 10.0],
        }
    )
    o = oyuncu_oznitelikleri(df)
    assert o.loc[0, ["PAR3", "FTR", "FG2_PCT", "BLK_36"]].isna().all()
    assert np.isnan(o.loc[1, "FG2_PCT"])
    assert not np.isinf(o.select_dtypes("number").to_numpy()).any()


def test_filtre_esikleri() -> None:
    """GP<20 veya MIN<10 elenir; sınır değerler kalır."""
    df = pd.DataFrame({"GP": [19, 20, 20, 30], "MIN": [20.0, 10.0, 9.9, 25.0]})
    f = filtrele(df, 20, 10.0)
    assert f.GP.tolist() == [20, 30]


def test_hacim_esikleri() -> None:
    """FG3A eşiğini aşan oyuncu sayıları sezon başına sayılır."""
    df = pd.DataFrame({"SEZON_YIL": [2000] * 4, "FG3A": [2.9, 3.0, 5.5, 8.0]})
    h = hacim_esikleri(df, [3, 5, 8])
    assert h.loc[0, ["ESIK_3", "ESIK_5", "ESIK_8"]].tolist() == [3, 2, 1]


def test_donem_liderleri_gp_agirlikli() -> None:
    """Dönem içi FG3A GP ağırlıklı ortalamadır; 2025 kendi dönemi olur."""
    df = pd.DataFrame(
        {
            "PLAYER_NAME": ["A", "A", "B", "A"],
            "SEZON_YIL": [2000, 2001, 2001, 2025],
            "GP": [10, 30, 50, 40],
            "FG3A": [2.0, 6.0, 1.0, 7.0],
            "FG3M": [1.0, 3.0, 0.0, 3.5],
        }
    )
    d = donem_liderleri(df, 5, 5)
    p = d[d.DONEM == "2000-2001"]
    assert p.iloc[0].PLAYER_NAME == "A"
    assert p.iloc[0].FG3A == 5.0
    assert p.iloc[0].FG3_PCT == 0.5
    assert p.iloc[0].SIRA == 1
    assert p.iloc[1].SIRA == 2
    assert (d.DONEM == "2025").sum() == 1
    assert "PLAYER_ID" not in d.columns
    kimlikli = donem_liderleri(df.assign(PLAYER_ID=[7, 7, 9, 7]), 5, 5)
    assert kimlikli.set_index("PLAYER_NAME").loc["B", "PLAYER_ID"] == 9
