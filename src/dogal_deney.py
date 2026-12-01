"""Doğal deney: üçlük çizgisinin 1994-95 → 1996-97 arasında kısaltılması (K-042).

NBA 1994-95 sezonunda üçlük çizgisini her noktada 22 feet'e (köşe mesafesine) indirdi,
1997-98'de kavisteki 23,75 feet'e geri aldı. Bu değişikliği takımlar seçmedi; kural açıldı ve
kapandı. Böylece "üçlük ucuzlayınca takımlar ne yapar?" sorusu iki kez, iki yönde sınanır:
kısalınca üçlük payı artmalı, geri uzayınca düşmeli. Sıradan sezonlardaki değişimler plasebo
karşılaştırmasıdır (o yıllarda kural değişmedi).

Geri dönüşte yalnızca kavis uzadı, köşe 22 feet'te kaldı; köşe üçlüğü kontrol grubu olarak
kullanmak mümkün görünür. Ama bölge verisi (1996-97'de başlar) sınıflandırmayı bugünkü çizgiye
göre yapar: kısa çizgiden atılan 22-23,75 feet arası üçlükler orta mesafe görünür
(`bolge_ucluk_karsilastirma`). Bu yüzden bölge bazında fark-farka yapılmaz.

Sınırlar: 1994-95'te başka kural değişiklikleri de vardı (el kontrolü kısıtlaması gibi);
deney yalnızca üçlüğün maliyeti ile denenme sıklığı arasındaki ilişkiyi sınar, 2000 sonrası
devrimin verime etkisini değil.
"""

from __future__ import annotations

from math import comb
from typing import Any

import numpy as np
import pandas as pd


def takim_oranlari(takim: pd.DataFrame) -> pd.DataFrame:
    """Takım × sezon toplamlarına PAR3 (FG3A / FGA) ve FG3_PCT ekler; girdi değiştirilmez.

    FGA'sı eksik (NaN) ya da sıfır olan satırlarda oranlar NaN'dır.
    """
    d = takim.copy()
    fga = d["FGA"].where(d["FGA"] > 0)
    d["PAR3"] = d["FG3A"] / fga
    d["FG3_PCT"] = d["FG3M"] / d["FG3A"].where(d["FG3A"] > 0)
    return d


def kisa_cizgi_degisimleri(takim: pd.DataFrame, ilk: int, son: int) -> pd.DataFrame:
    """Her franchise'ın çizgi kısalınca ve geri uzayınca üçlük payı (PAR3) değişimi.

    `ilk`..`son`: çizginin kısa olduğu sezonlar (1994..1996). FARK_KISALMA = PAR3(ilk) -
    PAR3(ilk - 1), FARK_UZAMA = PAR3(son + 1) - PAR3(son). İlgili iki sezondan biri olmayan
    franchise'ın o farkı NaN'dır (ör. 1995-96'da lige katılanların kısalma farkı yoktur).
    Çıktı: TEAM_ID, TAKIM (son kısa sezondaki ya da en son bilinen ad), dört PAR3 sütunu ve
    iki fark; TEAM_ID sıralı.
    """
    d = takim_oranlari(takim)
    yillar = {"ONCE": ilk - 1, "KISA_ILK": ilk, "KISA_SON": son, "SONRA": son + 1}
    p = d[d["SEZON_YIL"].isin(yillar.values())].pivot(
        index="TEAM_ID", columns="SEZON_YIL", values="PAR3")
    sonuc = pd.DataFrame(index=p.index)
    for ad, yil in yillar.items():
        sonuc[f"PAR3_{ad}"] = p[yil] if yil in p.columns else np.nan
    sonuc["FARK_KISALMA"] = sonuc["PAR3_KISA_ILK"] - sonuc["PAR3_ONCE"]
    sonuc["FARK_UZAMA"] = sonuc["PAR3_SONRA"] - sonuc["PAR3_KISA_SON"]
    adlar = (d[d["SEZON_YIL"] <= son + 1].sort_values("SEZON_YIL")
             .groupby("TEAM_ID").last())
    sonuc.insert(0, "TAKIM", (adlar["TEAM_CITY"] + " " + adlar["TEAM_NAME"]).reindex(sonuc.index))
    return sonuc.reset_index()


def takim_artis_paylari(takim: pd.DataFrame, sutun: str = "PAR3") -> pd.DataFrame:
    """Her sezon, bir önceki sezona göre `sutun`'u artan takımların payı (plasebo dağılımı).

    Yalnızca iki sezonda da değeri olan franchise'lar sayılır. Çıktı: SEZON_YIL, N (karşılaştırılan
    takım), ARTAN, PAY (ARTAN / N); ilk sezon ve karşılaştırılacak takımı olmayan sezonlar yoktur.
    """
    d = takim_oranlari(takim) if sutun in ("PAR3", "FG3_PCT") else takim.copy()
    p = d.pivot(index="SEZON_YIL", columns="TEAM_ID", values=sutun).sort_index()
    fark = p.diff()
    gecerli = p.notna() & p.shift(1).notna()
    n = gecerli.sum(axis=1)
    artan = ((fark > 0) & gecerli).sum(axis=1)
    sonuc = pd.DataFrame({"N": n, "ARTAN": artan})
    sonuc = sonuc[sonuc["N"] > 0]
    sonuc["PAY"] = sonuc["ARTAN"] / sonuc["N"]
    return sonuc.rename_axis("SEZON_YIL").reset_index()


def yillik_degisimler(lig_tarihce: pd.DataFrame, sutun: str = "PAR3") -> pd.DataFrame:
    """Lig serisinin bir önceki sezona göre değişimi ve bu değişimin büyüklük sırası.

    Çıktı: SEZON_YIL, DEGER, FARK, ARTIS_SIRASI (en büyük artış 1), AZALIS_SIRASI (en büyük
    düşüş 1). Değeri ya da bir önceki değeri eksik sezonların farkı yoktur (satır atılır).
    """
    d = lig_tarihce[["SEZON_YIL", sutun]].sort_values("SEZON_YIL").rename(columns={sutun: "DEGER"})
    d["FARK"] = d["DEGER"].diff()
    d = d.dropna(subset=["FARK"]).copy()
    d["ARTIS_SIRASI"] = d["FARK"].rank(ascending=False, method="min").astype(int)
    d["AZALIS_SIRASI"] = d["FARK"].rank(ascending=True, method="min").astype(int)
    return d.reset_index(drop=True)


def isaret_testi(basari: int, n: int) -> float:
    """İki yönlü kesin işaret testi p değeri (binom, p = 0,5): n denemede `basari` artış.

    Sıfır hipotezi: artış ve azalış eşit olasılıklı. p = 2 × P(X ≥ max(k, n - k)), 1'e kırpılır.
    """
    if n <= 0:
        raise ValueError("n pozitif olmalı")
    k = max(basari, n - basari)
    kuyruk = sum(comb(n, i) for i in range(k, n + 1)) / 2**n
    return min(1.0, 2 * kuyruk)


def bolge_ucluk_karsilastirma(bolge_sezon: pd.DataFrame, lig_tarihce: pd.DataFrame) -> pd.DataFrame:
    """Bölge verisindeki üçlük payını (köşe + kavis) resmi üçlük payıyla (PAR3) karşılaştırır.

    `bolge_sezon`: `saha.bolge_sezon_tablosu` çıktısı. Bölge sınıflandırması bugünkü çizgiye
    göredir; kısa çizgi sezonunda (1996-97) 22-23,75 feet arası üçlükler orta mesafe sayılır ve
    fark büyür. Çıktı: SEZON_YIL, BOLGE_UCLUK, PAR3, FARK (BOLGE_UCLUK - PAR3); ortak sezonlar.
    """
    ucluk = (bolge_sezon[bolge_sezon["BOLGE"].isin(["KOSE3", "KAVIS3"])]
             .groupby("SEZON_YIL")["FGA_PAYI"].sum().rename("BOLGE_UCLUK"))
    par3 = lig_tarihce.set_index("SEZON_YIL")["PAR3"]
    d = pd.concat([ucluk, par3], axis=1, join="inner")
    d["FARK"] = d["BOLGE_UCLUK"] - d["PAR3"]
    return d.rename_axis("SEZON_YIL").reset_index()


def kisa_cizgi_ozeti(lig_tarihce: pd.DataFrame, takim: pd.DataFrame, ilk: int,
                     son: int) -> dict[str, Any]:
    """Doğal deneyin rapor ve site için özeti (JSON'a yazılabilir sözlük).

    Lig: kısalmadan önceki, ilk kısa, son kısa ve geri dönüş sezonlarının PAR3, FG3_PCT,
    SUT_BASI_2 ve SUT_BASI_3 değerleri; kısalma yılındaki artışın ve geri dönüş yılındaki düşüşün
    tüm yıllık değişimler içindeki sırası. Takımlar: iki geçişte artan/azalan takım sayısı ve
    işaret testi p değerleri. Plasebo: kural değişmeyen sezonlarda üçlük payı artan takım payının
    ortalaması, en küçüğü ve en büyüğü.
    """
    lig = lig_tarihce.set_index("SEZON_YIL")
    yillar = {"once": ilk - 1, "kisa_ilk": ilk, "kisa_son": son, "sonra": son + 1}
    degerler = {
        sutun: {ad: float(lig.loc[yil, sutun]) for ad, yil in yillar.items()}
        for sutun in ("PAR3", "FG3_PCT", "SUT_BASI_2", "SUT_BASI_3")
    }
    y = yillik_degisimler(lig_tarihce).set_index("SEZON_YIL")
    d = kisa_cizgi_degisimleri(takim, ilk, son)
    kisalma, uzama = d["FARK_KISALMA"].dropna(), d["FARK_UZAMA"].dropna()
    p = takim_artis_paylari(takim)
    plasebo = p.loc[~p["SEZON_YIL"].isin([ilk, son + 1]), "PAY"]
    return {
        "ilk": int(ilk), "son": int(son), "yillar": {k: int(v) for k, v in yillar.items()},
        "lig": degerler,
        "kisalma_artis_sirasi": int(y.loc[ilk, "ARTIS_SIRASI"]),
        "uzama_azalis_sirasi": int(y.loc[son + 1, "AZALIS_SIRASI"]),
        "degisim_sayisi": int(len(y)),
        "degisim_ilk_yil": int(y.index.min()),
        "kisalma_n": int(len(kisalma)), "kisalma_artan": int((kisalma > 0).sum()),
        "kisalma_p": isaret_testi(int((kisalma > 0).sum()), int(len(kisalma))),
        "uzama_n": int(len(uzama)), "uzama_azalan": int((uzama < 0).sum()),
        "uzama_p": isaret_testi(int((uzama < 0).sum()), int(len(uzama))),
        "plasebo_ortalama": float(plasebo.mean()), "plasebo_min": float(plasebo.min()),
        "plasebo_maks": float(plasebo.max()), "plasebo_n": int(len(plasebo)),
    }
