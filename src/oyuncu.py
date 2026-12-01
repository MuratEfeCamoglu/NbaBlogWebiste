"""Oyuncu düzeyi öznitelikler: şut oranları, hacim eşikleri, dönem liderleri."""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

LOG = logging.getLogger(__name__)


def _bol(pay: pd.Series, payda: pd.Series) -> np.ndarray:
    """Payda > 0 ise pay/payda, aksi halde NaN döndürür (inf üretmez)."""
    p = pay.to_numpy(dtype=float)
    d = payda.to_numpy(dtype=float)
    sonuc = np.full(len(d), np.nan)
    gecerli = d > 0
    sonuc[gecerli] = p[gecerli] / d[gecerli]
    return sonuc


def filtrele(df: pd.DataFrame, min_gp: int, min_dakika: float) -> pd.DataFrame:
    """GP >= min_gp ve MIN >= min_dakika olan satırları döndürür (kopya)."""
    return df[(df["GP"] >= min_gp) & (df["MIN"] >= min_dakika)].copy()


def oyuncu_oznitelikleri(df: pd.DataFrame) -> pd.DataFrame:
    """PAR3, FTR, FG2_PCT ve BLK_36 sütunlarını ekleyen bir kopya döndürür.

    Payda sıfırsa değer NaN olur. Girdi değiştirilmez.
    """
    c = df.copy()
    c["PAR3"] = _bol(c["FG3A"], c["FGA"])
    c["FTR"] = _bol(c["FTA"], c["FGA"])
    c["FG2_PCT"] = _bol(c["FGM"] - c["FG3M"], c["FGA"] - c["FG3A"])
    c["BLK_36"] = _bol(36 * c["BLK"], c["MIN"])
    return c


def hacim_esikleri(df: pd.DataFrame, esikler: list[float]) -> pd.DataFrame:
    """Sezon başına maç başı FG3A >= eşik olan oyuncu sayısını verir (ESIK_<eşik>)."""
    sonuc = pd.DataFrame({"SEZON_YIL": sorted(df["SEZON_YIL"].unique())})
    for e in esikler:
        ad = f"ESIK_{e:g}"
        sayi = (df["FG3A"] >= e).groupby(df["SEZON_YIL"]).sum()
        sonuc[ad] = sonuc["SEZON_YIL"].map(sayi).astype(int)
    return sonuc


def donem_liderleri(df: pd.DataFrame, donem_uzunluk: int, n: int) -> pd.DataFrame:
    """Her dönemde GP ağırlıklı maç başı FG3A'ya göre ilk n oyuncuyu döndürür.

    Dönemler verideki ilk yıldan başlayıp donem_uzunluk yıllık dilimlerdir;
    tek yıllık dönem yalnızca yıl, diğerleri "bas-bit" etiketlenir.
    """
    ilk = int(df["SEZON_YIL"].min())
    parcalar: list[pd.DataFrame] = []
    d = df.copy()
    d["_BLOK"] = (d["SEZON_YIL"] - ilk) // donem_uzunluk
    for _, dilim in d.groupby("_BLOK"):
        bas, bit = int(dilim["SEZON_YIL"].min()), int(dilim["SEZON_YIL"].max())
        etiket = str(bas) if bas == bit else f"{bas}-{bit}"
        a = pd.DataFrame(
            {
                "PLAYER_NAME": dilim["PLAYER_NAME"],
                "GP": dilim["GP"],
                "A": dilim["FG3A"] * dilim["GP"],
                "M": dilim["FG3M"] * dilim["GP"],
            }
        )
        g = a.groupby("PLAYER_NAME").sum()
        t = pd.DataFrame(
            {
                "DONEM": etiket,
                "PLAYER_NAME": g.index,
                "FG3A": _bol(g["A"], g["GP"]),
                "FG3_PCT": _bol(g["M"], g["A"]),
            }
        )
        if "PLAYER_ID" in dilim.columns:
            # Sitedeki fotoğraflar için: adın dönemdeki son PLAYER_ID'si.
            kimlik = dilim.sort_values("SEZON_YIL").groupby("PLAYER_NAME")["PLAYER_ID"].last()
            t["PLAYER_ID"] = t["PLAYER_NAME"].map(kimlik).astype(int)
        t = t.sort_values("FG3A", ascending=False, kind="stable").head(n)
        t["SIRA"] = np.arange(1, len(t) + 1)
        parcalar.append(t)
    return pd.concat(parcalar, ignore_index=True)
