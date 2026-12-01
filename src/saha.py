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


def donem_etiketi(yillar: pd.Series, donem_uzunluk: int, ilk: int | None = None,
                  son: int | None = None) -> pd.Series:
    """Yılları `ilk` yıldan başlayan `donem_uzunluk` yıllık dilimlere etiketler ("2000-2004").

    `ilk`/`son` verilmezse verideki en küçük/büyük yıl kullanılır; oyuncu tablolarında lig
    dönemleriyle hizalı etiket için config aralığı verilir.
    """
    ilk = int(yillar.min()) if ilk is None else ilk
    son = int(yillar.max()) if son is None else son
    blok = (yillar - ilk) // donem_uzunluk
    bas = ilk + blok * donem_uzunluk
    bit = np.minimum(bas + donem_uzunluk - 1, son)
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


def harita_oyunculari(df: pd.DataFrame, n: int) -> pd.DataFrame:
    """Tüm sezonlardaki toplam üçlük denemesine (Σ maç başı FG3A × GP) göre ilk n oyuncu.

    Çıktı: PLAYER_ID, PLAYER_NAME (son sezondaki ad), FG3A_TOPLAM, ILK_YIL, SON_YIL;
    eşitlikte PLAYER_ID küçük olan önce gelir.
    """
    d = df.sort_values("SEZON_YIL").assign(_T=df["FG3A"] * df["GP"])
    g = d.groupby("PLAYER_ID").agg(
        PLAYER_NAME=("PLAYER_NAME", "last"), FG3A_TOPLAM=("_T", "sum"),
        ILK_YIL=("SEZON_YIL", "min"), SON_YIL=("SEZON_YIL", "max"),
    ).reset_index()
    g = g.sort_values(["FG3A_TOPLAM", "PLAYER_ID"], ascending=[False, True], kind="stable")
    return g.head(n).reset_index(drop=True)


# API'nin şut bölgesi adı → proje kodu (köşeler birleşik; geri saha haritaya girmez).
SUT_BOLGE_ESLEME: dict[str, str] = {
    "Restricted Area": "POTA_ALTI", "In The Paint (Non-RA)": "BOYALI", "Mid-Range": "ORTA",
    "Left Corner 3": "KOSE3", "Right Corner 3": "KOSE3", "Above the Break 3": "KAVIS3",
    "Backcourt": "GERI_SAHA",
}


def sut_hazirla(sut: pd.DataFrame, donem_uzunluk: int, ilk: int, son: int) -> pd.DataFrame:
    """Ham şut tablosuna saha koordinatı (feet), bölge kodu ve dönem ekler.

    `LOC_X/LOC_Y` potanın merkezine göre feet × 10'dur: X = pota_x + LOC_X/10,
    Y = pota_y + LOC_Y/10. Koordinatı eksik şutlar atılır.
    """
    d = sut.dropna(subset=["LOC_X", "LOC_Y"]).copy()
    d["X"] = SAHA["pota_x"] + d["LOC_X"] / 10
    d["Y"] = SAHA["pota_y"] + d["LOC_Y"] / 10
    d["BOLGE"] = d["SHOT_ZONE_BASIC"].map(SUT_BOLGE_ESLEME).fillna("GERI_SAHA")
    d["DONEM"] = donem_etiketi(d["SEZON_YIL"], donem_uzunluk, ilk, son)
    return d.reset_index(drop=True)


def oyuncu_bolge_tablosu(sut: pd.DataFrame) -> pd.DataFrame:
    """Oyuncu × dönem × bölge şut tablosu (`sut_hazirla` çıktısından).

    Her oyuncu için ayrıca DONEM = "Tümü" satırları vardır. Sütunlar: PLAYER_ID,
    PLAYER_NAME, DONEM, BOLGE, FGM, FGA, FGA_PAYI, FG_PCT, SUT_BASI. Geri saha alınmaz.
    """
    d = sut[sut["BOLGE"].isin(BOLGELER)]
    parcalar = []
    for donem_sutunu in ("DONEM", None):
        g = d.assign(DONEM="Tümü") if donem_sutunu is None else d
        t = g.groupby(["PLAYER_ID", "PLAYER_NAME", "DONEM", "BOLGE"], as_index=False).agg(
            FGM=("SHOT_MADE_FLAG", "sum"), FGA=("SHOT_MADE_FLAG", "size"))
        parcalar.append(t)
    t = pd.concat(parcalar, ignore_index=True)
    # Her oyuncu-dönemde beş bölge de satır olarak bulunsun (hiç şut yoksa FGA = 0).
    iskelet = t[["PLAYER_ID", "PLAYER_NAME", "DONEM"]].drop_duplicates().merge(
        pd.DataFrame({"BOLGE": BOLGELER}), how="cross")
    t = iskelet.merge(t, on=["PLAYER_ID", "PLAYER_NAME", "DONEM", "BOLGE"], how="left")
    t[["FGM", "FGA"]] = t[["FGM", "FGA"]].fillna(0).astype(int)
    t["_GRUP"] = t["PLAYER_ID"].astype(str) + "|" + t["DONEM"]
    t = _oranlar(t, "_GRUP").drop(columns="_GRUP")
    return t


def karsilastirma_donemleri(oyuncu_bolge: pd.DataFrame, oyuncu_id: int,
                            min_sut: int) -> tuple[str, str] | None:
    """Oyuncunun en az `min_sut` şutlu ilk ve son dönemini döndürür ("Tümü" hariç).

    Bu koşulu sağlayan iki farklı dönem yoksa None döner (kıyas yapılmaz).
    """
    t = oyuncu_bolge[(oyuncu_bolge["PLAYER_ID"] == oyuncu_id) & (oyuncu_bolge["DONEM"] != "Tümü")]
    n = t.groupby("DONEM")["FGA"].sum()
    uygun = sorted((d for d in n.index if n[d] >= min_sut), key=lambda d: int(d.split("-")[0]))
    return (uygun[0], uygun[-1]) if len(uygun) >= 2 else None


def sut_ornekle(sut: pd.DataFrame, n: int, random_state: int) -> pd.DataFrame:
    """Her oyuncu-dönemden en çok n şutu rastgele (tekrar üretilebilir) seçer.

    Yalnızca yarı sahadaki (0 ≤ Y ≤ derinlik) şutlar örneklenir; sıra korunur.
    """
    d = sut[(sut["Y"] >= 0) & (sut["Y"] <= SAHA["derinlik"])]
    parcalar = [
        g.sample(n=min(n, len(g)), random_state=random_state).sort_index()
        for _, g in d.groupby(["PLAYER_ID", "DONEM"], sort=True)
    ]
    return pd.concat(parcalar).reset_index(drop=True)


def oyuncu_sut_oku() -> pd.DataFrame:
    """`data/processed/oyuncu_sut.csv` dosyasını okur (`make veri` üretir)."""
    return pd.read_csv(yol_al("islenmis") / "oyuncu_sut.csv")
