"""Şut bölgeleri: sahanın hangi bölgesinden ne kadar ve ne verimle şut atıldığı (K-036).

Kaynak `data/processed/bolge_ham.csv` (takım × bölge × sezon toplamları,
`LeagueDashTeamShotLocations`). Takımlar toplanınca lig toplamı elde edilir.
Veri bölge düzeyindedir, tek tek şut koordinatı yoktur: ısı haritası beş bölgenin
renklendirilmesidir, bölge içi dağılım hakkında bilgi taşımaz.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.ayarlar import yol_al

# Haritada çizilen bölgeler, potadan dışarı doğru. Sol ve sağ köşe KOSE3'te birleşir.
BOLGELER: list[str] = ["POTA_ALTI", "BOYALI", "ORTA", "KOSE3", "KAVIS3"]
BOLGE_ADLARI: dict[str, str] = {
    "POTA_ALTI": "Pota altı",
    "BOYALI": "Boyalı alan",
    "ORTA": "Orta mesafe",
    "KOSE3": "Köşe üçlük",
    "KAVIS3": "Kavis üçlük",
}
BOLGE_DEGERI: dict[str, int] = {
    "POTA_ALTI": 2, "BOYALI": 2, "ORTA": 2, "KOSE3": 3, "KAVIS3": 3,
}
_KOSE_ESLEME: dict[str, str] = {"SOL_KOSE3": "KOSE3", "SAG_KOSE3": "KOSE3"}

# NBA yarı saha ölçüleri (feet). Çizim içindir; site/sablon.html aynı ölçüleri kullanır.
SAHA: dict[str, float] = {
    "genislik": 50.0, "derinlik": 47.0, "pota_x": 25.0, "pota_y": 5.25,
    "ra_yaricap": 4.0, "boyali_genislik": 16.0, "boyali_derinlik": 19.0,
    "ucluk_yaricap": 23.75, "kose_mesafe": 22.0,
}


def kose_yuksekligi() -> float:
    """Köşe üçlük çizgisinin kavisle birleştiği yükseklik (dip çizgiden, feet)."""
    r, k = SAHA["ucluk_yaricap"], SAHA["kose_mesafe"]
    return SAHA["pota_y"] + float(np.sqrt(r**2 - k**2))


def bolge_bul(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Saha koordinatlarını (feet; x soldan, y dip çizgiden) bölge kodlarına çevirir.

    Öncelik: pota altı → boyalı alan → köşe üçlük → kavis üçlük → orta mesafe.
    """
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    dx, dy = x - SAHA["pota_x"], y - SAHA["pota_y"]
    uzaklik = np.hypot(dx, dy)
    kose = (np.abs(dx) >= SAHA["kose_mesafe"]) & (y <= kose_yuksekligi())
    kavis = (uzaklik > SAHA["ucluk_yaricap"]) & (y > kose_yuksekligi())
    boyali = (np.abs(dx) <= SAHA["boyali_genislik"] / 2) & (y <= SAHA["boyali_derinlik"])
    return np.select(
        [uzaklik <= SAHA["ra_yaricap"], boyali, kose, kavis],
        ["POTA_ALTI", "BOYALI", "KOSE3", "KAVIS3"],
        default="ORTA",
    )


def _oranlar(t: pd.DataFrame, grup: str) -> pd.DataFrame:
    """FGM/FGA toplamlarından FGA_PAYI, FG_PCT ve SUT_BASI sütunlarını ekler."""
    t = t.copy()
    t["FGA_PAYI"] = t["FGA"] / t.groupby(grup)["FGA"].transform("sum")
    t["FG_PCT"] = np.where(t["FGA"] > 0, t["FGM"] / t["FGA"].where(t["FGA"] > 0), np.nan)
    t["SUT_BASI"] = t["FG_PCT"] * t["BOLGE"].map(BOLGE_DEGERI)
    return t


def bolge_sezon_tablosu(ham: pd.DataFrame) -> pd.DataFrame:
    """Takım × bölge ham tablosundan sezon × bölge lig tablosunu döndürür.

    Sütunlar: SEZON_YIL, BOLGE, FGM, FGA, FGA_PAYI (beş bölgenin toplamına göre),
    FG_PCT, SUT_BASI (isabet × bölge değeri). Geri saha şutları alınmaz.
    """
    d = ham.assign(BOLGE=ham["BOLGE"].replace(_KOSE_ESLEME))
    d = d[d["BOLGE"].isin(BOLGELER)]
    t = d.groupby(["SEZON_YIL", "BOLGE"], as_index=False)[["FGM", "FGA"]].sum()
    t["BOLGE"] = pd.Categorical(t["BOLGE"], categories=BOLGELER, ordered=True)
    t = t.sort_values(["SEZON_YIL", "BOLGE"]).reset_index(drop=True)
    t["BOLGE"] = t["BOLGE"].astype(str)
    return _oranlar(t, "SEZON_YIL")


def donem_etiketi(yillar: pd.Series, donem_uzunluk: int) -> pd.Series:
    """Yılları ilk yıldan başlayan `donem_uzunluk` yıllık dilimlere etiketler ("2000-2004")."""
    ilk = int(yillar.min())
    blok = (yillar - ilk) // donem_uzunluk
    bas = ilk + blok * donem_uzunluk
    bit = np.minimum(bas + donem_uzunluk - 1, int(yillar.max()))
    return pd.Series(
        [str(b) if b == e else f"{b}-{e}" for b, e in zip(bas, bit, strict=True)],
        index=yillar.index,
    )


def bolge_donem_tablosu(sezon: pd.DataFrame, donem_uzunluk: int) -> pd.DataFrame:
    """Sezon × bölge tablosunu dönemlere toplar; oranlar dönem toplamlarından hesaplanır."""
    d = sezon.assign(DONEM=donem_etiketi(sezon["SEZON_YIL"], donem_uzunluk))
    t = d.groupby(["DONEM", "BOLGE"], as_index=False, sort=False)[["FGM", "FGA"]].sum()
    return _oranlar(t, "DONEM")


def bolge_ham_oku() -> pd.DataFrame:
    """`data/processed/bolge_ham.csv` dosyasını okur (`make veri` üretir)."""
    return pd.read_csv(yol_al("islenmis") / "bolge_ham.csv")
