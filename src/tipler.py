"""Oyuncu tipleri: KMeans ile kümeleme, kural tabanlı adlandırma ve sezon payları."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.ayarlar import yol_al

LOG = logging.getLogger(__name__)

TIP_OZNITELIKLERI: list[str] = ["PAR3", "FTR", "AST_PCT", "REB_PCT", "BLK_36", "USG_PCT"]
SILUET_ORNEK_UST = 5000
ORNEK_ILK_SEZON = 2015
ORNEK_OYUNCU_SAYISI = 3
Z_YUKSEK = 0.5
Z_DUSUK = -0.5


def k_sec(
    X: np.ndarray, k_araligi: tuple[int, int], random_state: int
) -> tuple[int, dict[int, float]]:
    """Kapalı aralıktaki her k için silüet skorunu hesaplar, en yükseğini seçer.

    X ölçeklenmiş öznitelik matrisidir. 5000'den fazla satır varsa silüet
    random_state ile alınan 5000 satırlık örneklemde hesaplanır.
    Döner: (en iyi k, {k: skor}).
    """
    ornek = SILUET_ORNEK_UST if len(X) > SILUET_ORNEK_UST else None
    skorlar: dict[int, float] = {}
    for k in range(k_araligi[0], k_araligi[1] + 1):
        etiket = KMeans(n_clusters=k, n_init=10, random_state=random_state).fit_predict(X)
        skorlar[k] = float(
            silhouette_score(X, etiket, sample_size=ornek, random_state=random_state)
        )
    en_iyi = max(skorlar, key=lambda k: skorlar[k])
    return en_iyi, skorlar


def tip_adi_ver(profil: pd.DataFrame) -> dict[int, str]:
    """Profil ortalamalarının kümeler arası z-skorlarına göre tip adı verir.

    Kurallar sırayla denenir, ilk eşleşen kazanır (yüksek: z > Z_YUKSEK,
    düşük: z < Z_DUSUK). Aynı ad tekrar ederse TIP sırasıyla " (2)", " (3)"... eklenir.
    """
    ort = profil[TIP_OZNITELIKLERI].astype(float)
    std = ort.std(ddof=0).replace(0, np.nan)
    z = ((ort - ort.mean()) / std).fillna(0.0)
    adlar: dict[int, str] = {}
    sayac: dict[str, int] = {}
    for tip in profil.index:
        s = z.loc[tip]
        yuksek = lambda o: bool(s[o] > Z_YUKSEK)  # noqa: E731
        dusuk = lambda o: bool(s[o] < Z_DUSUK)  # noqa: E731
        uzun = yuksek("REB_PCT") and yuksek("BLK_36")
        if uzun and yuksek("PAR3"):
            ad = "Üçlük atan uzun"
        elif uzun and dusuk("PAR3"):
            ad = "Klasik uzun"
        elif yuksek("AST_PCT") and yuksek("USG_PCT"):
            ad = "Top taşıyan yaratıcı"
        elif yuksek("PAR3") and dusuk("USG_PCT"):
            ad = "3-and-D / spot-up"
        elif yuksek("USG_PCT") and yuksek("FTR"):
            ad = "Hücum odaklı skorer"
        else:
            ad = "Rol oyuncusu"
        sayac[ad] = sayac.get(ad, 0) + 1
        adlar[int(tip)] = ad if sayac[ad] == 1 else f"{ad} ({sayac[ad]})"
    return adlar


def _ornek_oyuncular(d: pd.DataFrame, X: np.ndarray, merkezler: np.ndarray, tip: int) -> str:
    """Tipin merkezine en yakın, 2015 sonrası, farklı 3 oyuncu adını birleştirir."""
    maske = ((d["TIP"] == tip) & (d["SEZON_YIL"] >= ORNEK_ILK_SEZON)).to_numpy()
    if not maske.any():
        return ""
    uzak = np.linalg.norm(X[maske] - merkezler[tip], axis=1)
    adaylar = d.loc[maske, "PLAYER_NAME"].iloc[np.argsort(uzak, kind="stable")]
    return ", ".join(adaylar.drop_duplicates().head(ORNEK_OYUNCU_SAYISI))


def tipleri_bul(
    df: pd.DataFrame, k_araligi: tuple[int, int], random_state: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Oyuncu-sezonları KMeans ile tiplere ayırır.

    Öznitelikleri eksik satırlar atılır, çağıran filtrelemeyi kendisi yapar.
    Döner: (girdi kopyası + TIP, TIP_ADI; profil tablosu: index TIP, TIP_ADI,
    öznitelik ortalamaları, N, ORNEK_OYUNCULAR).
    """
    d = df.dropna(subset=TIP_OZNITELIKLERI).copy().reset_index(drop=True)
    olcekleyici = StandardScaler().fit(d[TIP_OZNITELIKLERI].to_numpy(dtype=float))
    X = olcekleyici.transform(d[TIP_OZNITELIKLERI].to_numpy(dtype=float))
    k, skorlar = k_sec(X, k_araligi, random_state)
    LOG.info("Silüet skorları: %s -> k=%d", skorlar, k)
    km = KMeans(n_clusters=k, n_init=10, random_state=random_state).fit(X)
    d["TIP"] = km.labels_.astype(int)
    profil = d.groupby("TIP")[TIP_OZNITELIKLERI].mean()
    profil["N"] = d.groupby("TIP").size()
    adlar = tip_adi_ver(profil)
    profil.insert(0, "TIP_ADI", pd.Series(adlar))
    profil["ORNEK_OYUNCULAR"] = [
        _ornek_oyuncular(d, X, km.cluster_centers_, int(t)) for t in profil.index
    ]
    d["TIP_ADI"] = d["TIP"].map(adlar)
    profil.attrs["silhouette"] = skorlar  # tipler_kaydet için
    # tiplere_ata için: yeni satırlar aynı ölçek ve merkezlerle atanır (model yeniden kurulmaz).
    profil.attrs["olcekleyici"] = olcekleyici
    profil.attrs["kmeans"] = km
    return d, profil


def tiplere_ata(df: pd.DataFrame, profil: pd.DataFrame) -> pd.DataFrame:
    """Yeni oyuncu-sezonları `tipleri_bul` ile bulunmuş tiplere atar (K-046).

    Kümeleme yeniden yapılmaz: aynı ölçekleyici ve küme merkezleri kullanılır, böylece tiplerin
    tanımı değişmez. Öznitelikleri eksik satırlar atılır. Döner: girdi kopyası + TIP, TIP_ADI.
    """
    d = df.dropna(subset=TIP_OZNITELIKLERI).copy().reset_index(drop=True)
    X = profil.attrs["olcekleyici"].transform(d[TIP_OZNITELIKLERI].to_numpy(dtype=float))
    d["TIP"] = profil.attrs["kmeans"].predict(X).astype(int)
    d["TIP_ADI"] = d["TIP"].map(profil["TIP_ADI"])
    return d


def tip_paylari(df: pd.DataFrame) -> pd.DataFrame:
    """Sezon başına her tipin oyuncu payı: index SEZON_YIL, sütunlar TIP_ADI."""
    sayim = pd.crosstab(df["SEZON_YIL"], df["TIP_ADI"])
    return sayim.div(sayim.sum(axis=1), axis=0)


def tipler_yolu() -> Path:
    """Tip özetinin yazılacağı yol: reports/tipler.json."""
    return yol_al("raporlar") / "tipler.json"


def tipler_kaydet(
    profil: pd.DataFrame, paylar: pd.DataFrame, skorlar: dict[int, float], yol: Path
) -> None:
    """Tip profilini, sezon paylarını ve silüet skorlarını JSON olarak yazar."""
    kayit = {
        "k": int(len(profil)),
        "silhouette": {str(k): float(v) for k, v in skorlar.items()},
        "profil": profil.reset_index().to_dict(orient="records"),
        "paylar": {
            "yillar": [int(y) for y in paylar.index],
            "seriler": {str(ad): [float(v) for v in paylar[ad]] for ad in paylar.columns},
        },
    }
    Path(yol).write_text(json.dumps(kayit, ensure_ascii=False, indent=2), encoding="utf-8")
    LOG.info("Tipler yazıldı: %s", yol)
