"""Doğal deney (kısa üçlük çizgisi) testleri: elle hesaplanabilir sentetik takım paneli."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src import dogal_deney


def _panel() -> pd.DataFrame:
    """Üç takım, 1992-1998. Takım 3 lige 1995'te katılır. FGA hep 1000; PAR3 = FG3A / 1000."""
    par3 = {
        1: [0.08, 0.09, 0.15, 0.16, 0.17, 0.10, 0.11],
        2: [0.07, 0.07, 0.12, 0.13, 0.14, 0.09, 0.10],
        3: [None, None, None, 0.12, 0.13, 0.08, 0.08],
    }
    satirlar = []
    for takim, seri in par3.items():
        for yil, p in zip(range(1992, 1999), seri, strict=True):
            if p is None:
                continue
            satirlar.append({"SEZON_YIL": yil, "TEAM_ID": takim, "TEAM_CITY": f"Şehir{takim}",
                             "TEAM_NAME": f"Takım{takim}", "FGA": 1000.0, "FG3A": 1000 * p,
                             "FG3M": 350 * p})
    return pd.DataFrame(satirlar)


def test_kisa_cizgi_degisimleri() -> None:
    """Kısalma farkı 1994 - 1993, uzama farkı 1997 - 1996; sonradan katılanın kısalma farkı yok."""
    d = dogal_deney.kisa_cizgi_degisimleri(_panel(), 1994, 1996).set_index("TEAM_ID")
    assert d.loc[1, "FARK_KISALMA"] == pytest.approx(0.06)
    assert d.loc[1, "FARK_UZAMA"] == pytest.approx(-0.07)
    assert d.loc[2, "FARK_KISALMA"] == pytest.approx(0.05)
    assert np.isnan(d.loc[3, "FARK_KISALMA"])
    assert d.loc[3, "FARK_UZAMA"] == pytest.approx(-0.05)
    assert d.loc[1, "TAKIM"] == "Şehir1 Takım1"


def test_takim_artis_paylari() -> None:
    """Her sezon, iki sezonda da değeri olan takımlar arasında artanların payı."""
    p = dogal_deney.takim_artis_paylari(_panel()).set_index("SEZON_YIL")
    assert p.loc[1993, "N"] == 2 and p.loc[1993, "ARTAN"] == 1  # takım 2 yerinde saydı
    assert p.loc[1994, "PAY"] == 1.0
    assert p.loc[1996, "N"] == 3 and p.loc[1996, "PAY"] == 1.0
    assert p.loc[1997, "PAY"] == 0.0
    assert p.loc[1998, "ARTAN"] == 2  # takım 3 yerinde saydı
    assert 1992 not in p.index


def test_yillik_degisimler_siralar() -> None:
    """En büyük artış ve en büyük düşüş 1 numaralı sırayı alır; eksik değerli sezon atılır."""
    lig = pd.DataFrame({"SEZON_YIL": [1990, 1991, 1992, 1993, 1994],
                        "PAR3": [0.05, 0.06, 0.12, 0.08, np.nan]})
    d = dogal_deney.yillik_degisimler(lig).set_index("SEZON_YIL")
    assert list(d.index) == [1991, 1992, 1993]
    assert d.loc[1992, "ARTIS_SIRASI"] == 1 and d.loc[1993, "AZALIS_SIRASI"] == 1
    assert d.loc[1992, "FARK"] == pytest.approx(0.06)


def test_isaret_testi() -> None:
    """Kesin binom değerleri: 10/10 → 2/1024; 5/10 → 1; simetrik."""
    assert dogal_deney.isaret_testi(10, 10) == pytest.approx(2 / 1024)
    assert dogal_deney.isaret_testi(0, 10) == pytest.approx(2 / 1024)
    assert dogal_deney.isaret_testi(5, 10) == 1.0
    assert dogal_deney.isaret_testi(9, 10) == pytest.approx(2 * 11 / 1024)
    with pytest.raises(ValueError):
        dogal_deney.isaret_testi(0, 0)


def test_bolge_ucluk_karsilastirma() -> None:
    """Bölgelerdeki üçlük payı (köşe + kavis) resmi PAR3 ile ortak sezonlarda karşılaştırılır."""
    bolge = pd.DataFrame({"SEZON_YIL": [1996, 1996, 1996, 1997, 1997, 1997],
                          "BOLGE": ["ORTA", "KOSE3", "KAVIS3"] * 2,
                          "FGA_PAYI": [0.9, 0.03, 0.07, 0.84, 0.03, 0.13]})
    lig = pd.DataFrame({"SEZON_YIL": [1995, 1996, 1997], "PAR3": [0.2, 0.21, 0.16]})
    k = dogal_deney.bolge_ucluk_karsilastirma(bolge, lig).set_index("SEZON_YIL")
    assert list(k.index) == [1996, 1997]
    assert k.loc[1996, "BOLGE_UCLUK"] == pytest.approx(0.10)
    assert k.loc[1996, "FARK"] == pytest.approx(-0.11)


def test_kisa_cizgi_ozeti() -> None:
    """Özet: lig değerleri, sıralar, takım sayımları, p değerleri ve plasebo payı tutarlı."""
    panel = _panel()
    from src.lig import takim_lig_tablosu

    tam = panel.assign(GP=82, FGM=450.0, FTA=200, FTM=150, OREB=100, TOV=120,
                       PTS=1100, FG3M=panel["FG3A"] * 0.35)
    lig = takim_lig_tablosu(tam)
    o = dogal_deney.kisa_cizgi_ozeti(lig, tam, 1994, 1996)
    assert o["yillar"] == {"once": 1993, "kisa_ilk": 1994, "kisa_son": 1996, "sonra": 1997}
    assert o["lig"]["PAR3"]["kisa_ilk"] > o["lig"]["PAR3"]["once"]
    assert o["kisalma_artis_sirasi"] == 1 and o["uzama_azalis_sirasi"] == 1
    assert o["kisalma_n"] == 2 and o["kisalma_artan"] == 2
    assert o["uzama_n"] == 3 and o["uzama_azalan"] == 3
    assert o["kisalma_p"] == pytest.approx(dogal_deney.isaret_testi(2, 2))
    # Plasebo sezonları: 1993, 1995, 1996, 1998 (kural değişen 1994 ve 1997 hariç).
    assert o["plasebo_n"] == 4
    assert o["plasebo_ortalama"] == pytest.approx((0.5 + 1.0 + 1.0 + 2 / 3) / 4)
