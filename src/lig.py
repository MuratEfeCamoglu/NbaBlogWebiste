"""Lig geneli sezon tablosu ve şut matematiği.

İki kaynak vardır: oyuncu satırlarının toplamı (`lig_sezon_tablosu`, yaklaşık) ve resmi takım
toplamları (`takim_lig_tablosu`, K-040). Raporlanan lig tablosu takım toplamlarından gelir;
oyuncu toplamı yalnızca ikisinin ne kadar yakın olduğunu göstermek için hesaplanır
(`toplam_karsilastirma`).
"""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from src.ayarlar import ayarlari_yukle, loglama_kur, yol_al
from src.veri_topla import ham_birlesik_yolu, takim_ham_yolu

LOG = logging.getLogger(__name__)

TOPLAM_SUTUNLARI = ["FGA", "FGM", "FG3A", "FG3M", "FTA", "FTM", "OREB", "TOV", "PTS"]
# Oyuncu toplamı ile resmi takım toplamının karşılaştırıldığı sayımlar ve oranlar.
KARSILASTIRMA_TOPLAMLARI = ["FGA", "FG3A", "FTA", "OREB", "TOV", "PTS"]
KARSILASTIRMA_ORANLARI = ["PAR3", "TS_PCT", "PTS_100", "SUT_BASI"]


def lig_sezon_yolu() -> Path:
    """Lig sezon tablosunun yazılacağı yol: reports/lig_sezon.csv."""
    return yol_al("raporlar") / "lig_sezon.csv"


def lig_tarihce_yolu() -> Path:
    """1979-80'den başlayan lig tarihçesi tablosunun yolu: reports/lig_tarihce.csv."""
    return yol_al("raporlar") / "lig_tarihce.csv"


def _oranlari_ekle(t: pd.DataFrame, fta_katsayi: float) -> pd.DataFrame:
    """Sezon toplamlarından oran sütunlarını ekler (payda eksikse sonuç NaN olur)."""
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
    return t


def lig_sezon_tablosu(df: pd.DataFrame, fta_katsayi: float = 0.44) -> pd.DataFrame:
    """Oyuncu-sezon tablosundan sezon başına bir satırlık lig tablosu üretir.

    Maç başı değerler GP ile çarpılıp sezon toplamlarına çevrilir; oranlar
    toplamlardan türetilir. HUCUM = FGA - OREB + TOV + fta_katsayi * FTA.
    Girdi değiştirilmez; SEZON_YIL artan sıralıdır.
    """
    toplam = df[TOPLAM_SUTUNLARI].mul(df["GP"], axis=0)
    toplam["SEZON_YIL"] = df["SEZON_YIL"].to_numpy()
    t = toplam.groupby("SEZON_YIL").sum().sort_index()
    return _oranlari_ekle(t, fta_katsayi).reset_index()


def takim_lig_tablosu(takim: pd.DataFrame, fta_katsayi: float = 0.44) -> pd.DataFrame:
    """Resmi takım × sezon toplamlarından (`takim_ham.csv`) sezon başına lig tablosu (K-040).

    `lig_sezon_tablosu` ile aynı sütunlara ek olarak: TAKIM_SAYISI, TAKIM_MAC (takım maçı
    sayısı = Σ GP; her maç iki takım maçıdır), TEMPO (takım maçı başına hücum), FG3M_MAC
    (takım maçı başına isabetli üçlük) ve UCLUK_SAYI_PAYI (sayıların üçlükten gelen payı,
    3 × FG3M / PTS). Bir sezonda tek bir takımın FGA'sı bile eksikse (API 1979-80 → 1981-82'de
    deneme kaydı vermez) o sezonun FGA ve FG3A toplamı NaN olur; kısmi toplam yazılmaz.
    Girdi değiştirilmez; SEZON_YIL artan sıralıdır.
    """
    g = takim.groupby("SEZON_YIL")
    t = g[TOPLAM_SUTUNLARI].sum().astype(float)
    for sutun in ("FGA", "FG3A"):
        t.loc[g[sutun].apply(lambda s: s.isna().any()), sutun] = np.nan
    t = _oranlari_ekle(t, fta_katsayi)
    t["TAKIM_SAYISI"] = g.size()
    t["TAKIM_MAC"] = g["GP"].sum()
    t["TEMPO"] = t.HUCUM / t.TAKIM_MAC
    t["FG3M_MAC"] = t.FG3M / t.TAKIM_MAC
    t["UCLUK_SAYI_PAYI"] = 3 * t.FG3M / t.PTS
    return t.sort_index().reset_index()


def toplam_karsilastirma(oyuncu_lig: pd.DataFrame, takim_lig: pd.DataFrame) -> pd.DataFrame:
    """Oyuncu satırlarından toplanan lig değerlerinin resmi takım toplamlarından farkı.

    Ortak sezonlar için: her sayım için FARK_<sütun> = oyuncu / takım - 1 (göreli fark),
    her oran için FARK_<sütun> = oyuncu - takım (mutlak fark). SEZON_YIL artan sıralıdır.
    """
    o = oyuncu_lig.set_index("SEZON_YIL")
    t = takim_lig.set_index("SEZON_YIL")
    ortak = o.index.intersection(t.index).sort_values()
    o, t = o.loc[ortak], t.loc[ortak]
    sonuc = pd.DataFrame(index=ortak)
    for sutun in KARSILASTIRMA_TOPLAMLARI:
        sonuc[f"FARK_{sutun}"] = o[sutun] / t[sutun] - 1
    for sutun in KARSILASTIRMA_ORANLARI:
        sonuc[f"FARK_{sutun}"] = o[sutun] - t[sutun]
    return sonuc.reset_index()


def hucum_karsilastirma(takim_lig: pd.DataFrame, gelismis: pd.DataFrame) -> pd.DataFrame:
    """Formülle tahmin edilen hücum sayısını NBA'in resmi hücum sayısıyla karşılaştırır.

    `gelismis`: takım × sezon resmi POSS (`takim_gelismis.csv`). Ortak sezonlar için
    SEZON_YIL, HUCUM (formül), POSS (Σ resmi), FARK (HUCUM / POSS - 1), TEMPO (formül, takım
    maçı başına) ve TEMPO_RESMI (Σ POSS / takım maçı).
    """
    resmi = gelismis.groupby("SEZON_YIL")["POSS"].sum()
    t = takim_lig.set_index("SEZON_YIL")
    ortak = t.index.intersection(resmi.index).sort_values()
    sonuc = pd.DataFrame({
        "HUCUM": t.loc[ortak, "HUCUM"], "POSS": resmi.loc[ortak].astype(float),
    }, index=ortak)
    sonuc["FARK"] = sonuc["HUCUM"] / sonuc["POSS"] - 1
    sonuc["TEMPO"] = t.loc[ortak, "TEMPO"]
    sonuc["TEMPO_RESMI"] = sonuc["POSS"] / t.loc[ortak, "TAKIM_MAC"]
    return sonuc.rename_axis("SEZON_YIL").reset_index()


def main() -> None:
    """Takım toplamlarından lig tablolarını üretip reports/ altına yazar.

    `lig_tarihce.csv` tüm sezonları, `lig_sezon.csv` config aralığını (ana analiz) içerir.
    """
    ayar = ayarlari_yukle()
    tarihce = takim_lig_tablosu(pd.read_csv(takim_ham_yolu()), ayar["lig"]["hucum_fta_katsayi"])
    bas, bit = ayar["veri"]["baslangic_yil"], ayar["veri"]["bitis_yil"]
    tarihce.to_csv(lig_tarihce_yolu(), index=False)
    lig = tarihce[tarihce["SEZON_YIL"].between(bas, bit)]
    lig.to_csv(lig_sezon_yolu(), index=False)
    LOG.info("Lig tabloları yazıldı: %d + %d sezon (oyuncu tablosu: %s)", len(tarihce), len(lig),
             ham_birlesik_yolu().name)


if __name__ == "__main__":
    loglama_kur()
    main()
