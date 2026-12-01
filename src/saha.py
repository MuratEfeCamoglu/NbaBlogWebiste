"""Şut bölgeleri: sahanın hangi bölgesinden ne kadar ve ne verimle şut atıldığı (K-036).

Kaynak `data/processed/bolge_ham.csv` (takım × bölge × sezon toplamları,
`LeagueDashTeamShotLocations`). Takımlar toplanınca lig toplamı elde edilir.
Lig ısı haritası beş bölgenin renklendirilmesidir; bölge içi dağılım için seçili oyuncuların
şut koordinatları (K-037), daha ince mesafe için 5 feet'lik dilimler ve tüm oyuncuların bölge
toplamları (K-043) ayrıca okunur.
"""

from __future__ import annotations

from typing import Any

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
    dönemleriyle hizalı etiket için config aralığı verilir. `ilk`'ten önceki yıllar (ana
    aralıktan önceki erken sezonlar) tek bir erken dönemde toplanır ("1997-1999").
    """
    ilk = int(yillar.min()) if ilk is None else ilk
    son = int(yillar.max()) if son is None else son
    blok = (yillar - ilk) // donem_uzunluk
    bas = ilk + blok * donem_uzunluk
    bit = np.minimum(bas + donem_uzunluk - 1, son)
    etiket = pd.Series(
        [str(b) if b == e else f"{b}-{e}" for b, e in zip(bas, bit, strict=True)],
        index=yillar.index,
    )
    erken = yillar < ilk
    if erken.any():
        e_bas = int(yillar[erken].min())
        etiket[erken] = str(e_bas) if e_bas == ilk - 1 else f"{e_bas}-{ilk - 1}"
    return etiket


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


# --- Mesafe dilimleri, ikilik isabetinin ayrıştırılması, tüm oyuncularda bölgeler (K-043) --

# 5 feet'lik dilimler; 30 feet ve ötesi (çoğu yarı saha gerisi ve son saniye atışı) birleşik.
MESAFELER: list[str] = ["0-4", "5-9", "10-14", "15-19", "20-24", "25-29", "30+"]
MESAFE_ADLARI: dict[str, str] = {
    "0-4": "5 ft'ten yakın", "5-9": "5–9 ft", "10-14": "10–14 ft", "15-19": "15–19 ft",
    "20-24": "20–24 ft", "25-29": "25–29 ft", "30+": "30 ft ve ötesi",
}
_UZAK_ESLEME: dict[str, str] = {"30-34": "30+", "35-39": "30+", "40+": "30+"}
IKILIK_BOLGELERI: list[str] = ["POTA_ALTI", "BOYALI", "ORTA"]


def mesafe_sezon_tablosu(ham: pd.DataFrame) -> pd.DataFrame:
    """Takım × mesafe dilimi ham tablosundan (`mesafe_ham.csv`) sezon × dilim lig tablosu.

    30 feet ve ötesi tek dilimde ("30+") birleşir. Sütunlar: SEZON_YIL, MESAFE, FGM, FGA,
    FGA_PAYI (sezonun tüm şutlarına göre), FG_PCT; dilimler `MESAFELER` sırasındadır.
    """
    d = ham.assign(MESAFE=ham["MESAFE"].replace(_UZAK_ESLEME))
    t = d.groupby(["SEZON_YIL", "MESAFE"], as_index=False)[["FGM", "FGA"]].sum()
    t["MESAFE"] = pd.Categorical(t["MESAFE"], categories=MESAFELER, ordered=True)
    t = t.sort_values(["SEZON_YIL", "MESAFE"]).reset_index(drop=True)
    t["MESAFE"] = t["MESAFE"].astype(str)
    t["FGA_PAYI"] = t["FGA"] / t.groupby("SEZON_YIL")["FGA"].transform("sum")
    t["FG_PCT"] = t["FGM"] / t["FGA"].where(t["FGA"] > 0)
    return t


def iki_sayilik_ayristirma(bolge_sezon: pd.DataFrame, ilk: int, son: int) -> dict[str, Any]:
    """İkilik isabetinin (2P%) `ilk` → `son` sezon değişimini iki parçaya ayırır.

    2P% = Σ w_b · p_b; b: pota altı, boyalı alan, orta mesafe; w_b: ikilik denemeleri içindeki
    pay, p_b: bölgenin isabet oranı. Δ2P% = Σ Δw_b · p̄_b (bileşim: denemelerin bölgeler
    arasında kayması) + Σ w̄_b · Δp_b (bölge içi isabet); çubuklu değerler iki sezonun
    ortalamasıdır, iki parçanın toplamı Δ'ya tam eşittir (artık terim yoktur).
    Döner: ilk, son, fg2_ilk, fg2_son, fark, bilesim, isabet, bilesim_payi (bileşim / fark) ve
    `bolgeler`: her ikilik bölgesi için kod, w_ilk, w_son, p_ilk, p_son, bilesim, isabet.
    """
    d = bolge_sezon[bolge_sezon["BOLGE"].isin(IKILIK_BOLGELERI)]

    def sezon_degerleri(yil: int) -> tuple[pd.Series, pd.Series]:
        s = d[d["SEZON_YIL"] == yil].set_index("BOLGE").loc[IKILIK_BOLGELERI]
        return s["FGA"] / s["FGA"].sum(), s["FGM"] / s["FGA"]

    w0, p0 = sezon_degerleri(ilk)
    w1, p1 = sezon_degerleri(son)
    bilesim = (w1 - w0) * (p0 + p1) / 2
    isabet = (w0 + w1) / 2 * (p1 - p0)
    fg2_ilk, fg2_son = float((w0 * p0).sum()), float((w1 * p1).sum())
    fark = fg2_son - fg2_ilk
    return {
        "ilk": int(ilk), "son": int(son), "fg2_ilk": fg2_ilk, "fg2_son": fg2_son, "fark": fark,
        "bilesim": float(bilesim.sum()), "isabet": float(isabet.sum()),
        "bilesim_payi": float(bilesim.sum() / fark) if fark else float("nan"),
        "bolgeler": [
            {"kod": b, "w_ilk": float(w0[b]), "w_son": float(w1[b]), "p_ilk": float(p0[b]),
             "p_son": float(p1[b]), "bilesim": float(bilesim[b]), "isabet": float(isabet[b])}
            for b in IKILIK_BOLGELERI
        ],
    }


def oyuncu_bolge_sezon_tablosu(ham: pd.DataFrame, oyuncular: pd.DataFrame) -> pd.DataFrame:
    """Tüm oyuncuların bölge toplamlarını (`oyuncu_bolge_ham.csv`) oyuncu-sezonlarla eşleştirir.

    `oyuncular`: en az PLAYER_ID, SEZON_YIL, GP sütunlu (filtrelenmiş) oyuncu-sezon tablosu;
    yalnızca bu satırlar kalır. Aynı oyuncu-sezonun birden fazla satırı toplanır; köşeler
    birleşir, geri saha alınmaz. Çıktı (geniş): PLAYER_ID, SEZON_YIL, GP, her bölge için
    FGA_<BOLGE>, FGA_TOPLAM (beş bölge) ve PAY_<BOLGE> (FGA_TOPLAM = 0 ise NaN).
    """
    d = ham.assign(BOLGE=ham["BOLGE"].replace(_KOSE_ESLEME))
    d = d[d["BOLGE"].isin(BOLGELER)]
    p = d.pivot_table(index=["PLAYER_ID", "SEZON_YIL"], columns="BOLGE", values="FGA",
                      aggfunc="sum", fill_value=0).reindex(columns=BOLGELER, fill_value=0)
    p.columns = [f"FGA_{b}" for b in BOLGELER]
    t = oyuncular[["PLAYER_ID", "SEZON_YIL", "GP"]].merge(
        p.reset_index(), on=["PLAYER_ID", "SEZON_YIL"], how="inner")
    t["FGA_TOPLAM"] = t[[f"FGA_{b}" for b in BOLGELER]].sum(axis=1)
    toplam = t["FGA_TOPLAM"].where(t["FGA_TOPLAM"] > 0)
    for b in BOLGELER:
        t[f"PAY_{b}"] = t[f"FGA_{b}"] / toplam
    return t.sort_values(["PLAYER_ID", "SEZON_YIL"]).reset_index(drop=True)


def orta_mesafe_sayilari(oyuncu_bolge: pd.DataFrame, esik: float) -> pd.DataFrame:
    """Sezon başına maç başı en az `esik` orta mesafe deneyen oyuncu sayısı ve medyan pay.

    Maç başı deneme, `hacim_esikleri` ile aynı ölçekte olsun diye 1 ondalığa yuvarlanır
    (API'nin maç başı FG3A'sı da öyledir). Çıktı: SEZON_YIL, ORTA_OYUNCU, ORTA_PAY_MEDYAN
    (oyuncuların şutları içinde orta mesafe payının medyanı).
    """
    mac_basi = (oyuncu_bolge["FGA_ORTA"] / oyuncu_bolge["GP"]).round(1)
    g = oyuncu_bolge.assign(_UYGUN=mac_basi >= esik).groupby("SEZON_YIL")
    return pd.DataFrame({
        "ORTA_OYUNCU": g["_UYGUN"].sum().astype(int),
        "ORTA_PAY_MEDYAN": g["PAY_ORTA"].median(),
    }).reset_index()


def grup_orta_payi(oyuncu_bolge: pd.DataFrame, gruplar: pd.DataFrame, donem_uzunluk: int,
                   ilk: int, son: int) -> pd.DataFrame:
    """Grup (ör. oyuncu tipi) × dönem bazında orta mesafenin şut payı (toplamlardan).

    `gruplar`: PLAYER_ID, SEZON_YIL, GRUP sütunları. Pay = Σ FGA_ORTA / Σ FGA_TOPLAM.
    Çıktı: index GRUP, sütunlar dönem etiketleri (`donem_etiketi`, `ilk`/`son` hizalı).
    """
    d = oyuncu_bolge.merge(gruplar[["PLAYER_ID", "SEZON_YIL", "GRUP"]],
                           on=["PLAYER_ID", "SEZON_YIL"], how="inner")
    d["DONEM"] = donem_etiketi(d["SEZON_YIL"], donem_uzunluk, ilk, son)
    t = d.groupby(["GRUP", "DONEM"], sort=False)[["FGA_ORTA", "FGA_TOPLAM"]].sum()
    pay = (t["FGA_ORTA"] / t["FGA_TOPLAM"]).unstack("DONEM")
    sira = sorted(pay.columns, key=lambda e: int(str(e).split("-")[0]))
    return pay[sira]
