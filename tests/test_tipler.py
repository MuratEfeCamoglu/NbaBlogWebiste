"""src/tipler.py testleri: sentetik veriyle, ağ ve gerçek veri olmadan."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src.tipler import (
    TIP_OZNITELIKLERI,
    k_sec,
    tip_adi_ver,
    tip_paylari,
    tipler_kaydet,
    tiplere_ata,
    tipleri_bul,
)


def _kumeli_veri(n_kume: int = 3, kume_boyut: int = 60, tohum: int = 0) -> pd.DataFrame:
    """Ayrık Gauss kümelerinden oyuncu-sezon tablosu üretir."""
    rng = np.random.default_rng(tohum)
    parcalar = []
    for i in range(n_kume):
        merkez = np.full(len(TIP_OZNITELIKLERI), 10.0 * i)
        x = rng.normal(merkez, 0.3, size=(kume_boyut, len(TIP_OZNITELIKLERI)))
        parcalar.append(pd.DataFrame(x, columns=TIP_OZNITELIKLERI))
    df = pd.concat(parcalar, ignore_index=True)
    df["PLAYER_ID"] = np.arange(len(df))
    df["PLAYER_NAME"] = [f"Oyuncu {i}" for i in range(len(df))]
    df["SEZON_YIL"] = 2010 + (np.arange(len(df)) % 16)
    return df


def test_deterministik() -> None:
    """Aynı girdi iki çağrıda aynı TIP atamasını verir."""
    df = _kumeli_veri()
    a, _ = tipleri_bul(df, (2, 5), 42)
    b, _ = tipleri_bul(df, (2, 5), 42)
    assert (a["TIP"].to_numpy() == b["TIP"].to_numpy()).all()


def test_k_araliginda() -> None:
    """Seçilen k kapalı aralıkta kalır."""
    x = _kumeli_veri()[TIP_OZNITELIKLERI].to_numpy()
    k, skorlar = k_sec(x, (4, 8), 42)
    assert 4 <= k <= 8
    assert set(skorlar) == {4, 5, 6, 7, 8}


def test_belirgin_kumeler_bulunur() -> None:
    """Üç ayrık küme için k=3 seçilir."""
    x = _kumeli_veri()[TIP_OZNITELIKLERI].to_numpy()
    k, _ = k_sec(x, (2, 5), 42)
    assert k == 3


def test_paylar_toplami_bir() -> None:
    """Her sezonun tip payları toplamı 1'dir."""
    df, _ = tipleri_bul(_kumeli_veri(), (2, 5), 42)
    paylar = tip_paylari(df)
    assert paylar.index.name == "SEZON_YIL"
    assert np.allclose(paylar.sum(axis=1), 1.0)


def test_nan_satirlar_atilir() -> None:
    """Öznitelikleri eksik satırlar çıktıda yer almaz; girdi değişmez."""
    df = _kumeli_veri()
    df.loc[[0, 5, 70], "USG_PCT"] = np.nan
    kopya = df.copy()
    sonuc, profil = tipleri_bul(df, (2, 5), 42)
    assert len(sonuc) == len(df) - 3
    assert sonuc[TIP_OZNITELIKLERI].notna().all().all()
    assert profil["N"].sum() == len(sonuc)
    pd.testing.assert_frame_equal(df, kopya)


def test_adlar_benzersiz() -> None:
    """Tip adları birbirinden farklıdır ve tip_adi_ver aynı adı sonekle ayırır."""
    df, profil = tipleri_bul(_kumeli_veri(), (2, 5), 42)
    assert profil["TIP_ADI"].is_unique
    assert set(df["TIP_ADI"]) == set(profil["TIP_ADI"])
    duz = pd.DataFrame(
        {o: [0.1, 0.1, 0.1] for o in TIP_OZNITELIKLERI},
        index=pd.Index([0, 1, 2], name="TIP"),
    )
    adlar = tip_adi_ver(duz)
    assert adlar == {0: "Rol oyuncusu", 1: "Rol oyuncusu (2)", 2: "Rol oyuncusu (3)"}


def test_isimlendirme_kurallari() -> None:
    """Belirgin profiller beklenen adları alır."""
    p = pd.DataFrame(
        {
            "PAR3": [0.5, 0.0, 0.2, 0.2, 0.2],
            "FTR": [0.2, 0.3, 0.2, 0.2, 0.2],
            "AST_PCT": [0.1, 0.1, 0.4, 0.1, 0.1],
            "REB_PCT": [0.2, 0.2, 0.05, 0.05, 0.05],
            "BLK_36": [2.0, 2.0, 0.2, 0.2, 0.2],
            "USG_PCT": [0.2, 0.2, 0.3, 0.1, 0.2],
        },
        index=pd.Index(range(5), name="TIP"),
    )
    adlar = tip_adi_ver(p)
    assert adlar[0] == "Üçlük atan uzun"
    assert adlar[1] == "Klasik uzun"
    assert adlar[2] == "Top taşıyan yaratıcı"


def test_profil_ve_kaydet(tmp_path) -> None:
    """Profil sütunları tamdır; JSON beklenen yapıda yazılır."""
    df, profil = tipleri_bul(_kumeli_veri(), (2, 5), 42)
    for s in [*TIP_OZNITELIKLERI, "TIP_ADI", "N", "ORNEK_OYUNCULAR"]:
        assert s in profil.columns
    assert profil.index.name == "TIP"
    # 2015 sonrası yalnızca; en fazla 3 farklı ad
    assert all(len(str(s).split(", ")) <= 3 for s in profil["ORNEK_OYUNCULAR"])
    paylar = tip_paylari(df)
    yol = tmp_path / "tipler.json"
    tipler_kaydet(profil, paylar, {2: 0.5, 3: 0.9}, yol)
    d = json.loads(yol.read_text(encoding="utf-8"))
    assert d["k"] == len(profil)
    assert d["silhouette"] == {"2": 0.5, "3": 0.9}
    assert len(d["profil"]) == len(profil)
    assert d["paylar"]["yillar"] == [int(y) for y in paylar.index]
    assert set(d["paylar"]["seriler"]) == set(paylar.columns)


def test_tiplere_ata_egitim_satirlarini_ayni_tipe_atar() -> None:
    """Kümeleme yeniden yapılmadan atanan satırlar, eğitimdeki tiplerini alır; yeni satırlar
    en yakın merkeze gider; öznitelikleri eksik satır atılır."""
    df = _kumeli_veri()
    tipli, profil = tipleri_bul(df, (2, 5), 42)
    atanan = tiplere_ata(df, profil)
    assert (atanan["TIP"].to_numpy() == tipli["TIP"].to_numpy()).all()
    assert (atanan["TIP_ADI"] == tipli["TIP_ADI"]).all()
    yeni = df.head(2).copy()
    yeni.loc[1, TIP_OZNITELIKLERI[0]] = np.nan
    yeni_atanan = tiplere_ata(yeni, profil)
    assert len(yeni_atanan) == 1 and yeni_atanan["TIP"].iloc[0] == tipli["TIP"].iloc[0]
