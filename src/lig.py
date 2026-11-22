"""Lig geneli sezon tablosu ve şut matematiği."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from src.ayarlar import ayarlari_yukle, loglama_kur, yol_al
from src.veri_topla import ham_birlesik_yolu

LOG = logging.getLogger(__name__)

TOPLAM_SUTUNLARI = ["FGA", "FGM", "FG3A", "FG3M", "FTA", "FTM", "OREB", "TOV", "PTS"]


def lig_sezon_yolu() -> Path:
    """Lig sezon tablosunun yazılacağı yol: reports/lig_sezon.csv."""
    return yol_al("raporlar") / "lig_sezon.csv"


def lig_sezon_tablosu(df: pd.DataFrame, fta_katsayi: float = 0.44) -> pd.DataFrame:
    """Oyuncu-sezon tablosundan sezon başına bir satırlık lig tablosu üretir.

    Maç başı değerler GP ile çarpılıp sezon toplamlarına çevrilir; oranlar
    toplamlardan türetilir. HUCUM = FGA - OREB + TOV + fta_katsayi * FTA.
    Girdi değiştirilmez; SEZON_YIL artan sıralıdır.
    """
    toplam = df[TOPLAM_SUTUNLARI].mul(df["GP"], axis=0)
    toplam["SEZON_YIL"] = df["SEZON_YIL"].to_numpy()
    t = toplam.groupby("SEZON_YIL").sum().sort_index()
    t["FG2A"] = t.FGA - t.FG3A
    t["FG2M"] = t.FGM - t.FG3M
    t["FG2_PCT"] = t.FG2M / t.FG2A
    t["FG3_PCT"] = t.FG3M / t.FG3A
    t["PAR3"] = t.FG3A / t.FGA
    t["HUCUM"] = t.FGA - t.OREB + t.TOV + fta_katsayi * t.FTA
    t["FG3A_100"] = 100 * t.FG3A / t.HUCUM
    t["PTS_100"] = 100 * t.PTS / t.HUCUM
    t["TS_PCT"] = t.PTS / (2 * (t.FGA + fta_katsayi * t.FTA))
    t["SUT_BASI_2"] = 2 * t.FG2_PCT
    t["SUT_BASI_3"] = 3 * t.FG3_PCT
    t["SUT_BASI"] = (2 * t.FG2M + 3 * t.FG3M) / t.FGA
    return t.reset_index()


def main() -> None:
    """Ana tablodan lig sezon tablosunu üretip reports/lig_sezon.csv'ye yazar."""
    ayar = ayarlari_yukle()
    df = pd.read_csv(ham_birlesik_yolu())
    t = lig_sezon_tablosu(df, ayar["lig"]["hucum_fta_katsayi"])
    t.to_csv(lig_sezon_yolu(), index=False)
    LOG.info("Lig tablosu yazıldı: %s (%d sezon)", lig_sezon_yolu(), len(t))


if __name__ == "__main__":
    loglama_kur()
    main()
