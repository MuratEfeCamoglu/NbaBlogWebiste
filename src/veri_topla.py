"""nba_api üzerinden sezon bazlı oyuncu istatistiklerini toplar, önbelleğe alır ve birleştirir.

Kaynak: `LeagueDashPlayerStats` (Normal Sezon, PerGame), `Base` ve `Advanced` ölçümleri;
şut bölgeleri için `LeagueDashTeamShotLocations` (By Zone, Totals; K-036); seçili
oyuncuların şut koordinatları için `ShotChartDetail` (K-037).
Önbellek: `data/raw/{olcum}_{yil}.csv` ve `data/raw/Bolge_{yil}.csv`. Önbellekte dosya
varsa API'ye gidilmez; önbellek hiçbir koşulda silinmez (İskelet.md §7.3).
"""

from __future__ import annotations

import argparse
import logging
import time
from pathlib import Path

import pandas as pd

from src.ayarlar import ayarlari_yukle, loglama_kur, yol_al

LOG = logging.getLogger(__name__)

OLCUMLER: tuple[str, ...] = ("Base", "Advanced")

# API sütun adları beklenenden farklı gelirse tek yerden eşlenir (Agent.md §8).
SUTUN_ESLEME: dict[str, str] = {}

BASE_SUTUNLAR: list[str] = [
    "PLAYER_ID", "PLAYER_NAME", "TEAM_ID", "TEAM_ABBREVIATION", "AGE", "GP", "MIN",
    "FGM", "FGA", "FG3M", "FG3A", "FTM", "FTA", "OREB", "DREB", "REB", "AST", "TOV",
    "STL", "BLK", "PF", "PTS", "PLUS_MINUS",
]
ADVANCED_SUTUNLAR: list[str] = [
    "PLAYER_ID", "USG_PCT", "TS_PCT", "EFG_PCT", "AST_PCT", "REB_PCT", "PIE", "PACE",
    "OFF_RATING", "DEF_RATING",
]
TOPLANAN_SUTUNLAR: set[str] = {"GP"}


def sezon_dizgesi(yil: int) -> str:
    """Başlangıç yılını nba_api sezon biçimine çevirir (2000 → "2000-01")."""
    return f"{yil}-{str(yil + 1)[-2:]}"


def onbellek_yolu(yil: int, olcum: str) -> Path:
    """Bir sezon/ölçüm çiftinin önbellek dosya yolunu döndürür."""
    return yol_al("ham") / f"{olcum}_{yil}.csv"


def _api_istegi(yil: int, olcum: str, timeout: float) -> pd.DataFrame:
    """Tek bir API isteği yapar (geri çekilme mantığı çağırandadır)."""
    from nba_api.stats.endpoints import leaguedashplayerstats

    yanit = leaguedashplayerstats.LeagueDashPlayerStats(
        season=sezon_dizgesi(yil),
        season_type_all_star="Regular Season",
        per_mode_detailed="PerGame",
        measure_type_detailed_defense=olcum,
        timeout=timeout,
    )
    df = yanit.get_data_frames()[0]
    if df.empty:
        raise ValueError(f"{sezon_dizgesi(yil)} {olcum}: API boş tablo döndürdü")
    return df


def _onbellekli_cek(yol: Path, istek, etiket: str) -> pd.DataFrame:
    """Önbellek varsa okur; yoksa `istek(timeout)` ile üstel geri çekilmeli çeker ve yazar.

    `max_deneme` deneme sonunda hâlâ başarısızsa son hata yeniden fırlatılır.
    """
    if yol.exists():
        return pd.read_csv(yol)
    ayar = ayarlari_yukle()["veri"]
    son_hata: Exception | None = None
    for deneme in range(1, int(ayar["max_deneme"]) + 1):
        try:
            df = istek(float(ayar["timeout_sn"]))
            df.to_csv(yol, index=False)
            LOG.info("%s: %d satır API'den çekildi", etiket, len(df))
            time.sleep(float(ayar["bekleme_sn"]))
            return df
        except Exception as hata:  # noqa: BLE001 — her hata loglanır ve yeniden denenir
            son_hata = hata
            bekleme = 2**deneme
            LOG.warning(
                "%s deneme %d başarısız (%s: %s); %d sn bekleniyor",
                etiket, deneme, type(hata).__name__, hata, bekleme,
            )
            time.sleep(bekleme)
    assert son_hata is not None
    raise son_hata


def sezon_cek(yil: int, olcum: str) -> pd.DataFrame:
    """Bir sezonun ölçüm tablosunu döndürür: önbellek varsa oradan, yoksa API'den (backoff'lu).

    API'den başarıyla gelen veri önbelleğe yazılır. `max_deneme` deneme sonunda hâlâ
    başarısızsa son hata yeniden fırlatılır.
    """
    return _onbellekli_cek(
        onbellek_yolu(yil, olcum),
        lambda timeout: _api_istegi(yil, olcum, timeout),
        f"{sezon_dizgesi(yil)} {olcum}",
    )


# --- Şut bölgeleri (K-036) -------------------------------------------------------------

# API bölge adı → proje kodu. "Corner 3" sol + sağ köşenin toplamıdır; çift sayımı önlemek
# için alınmaz. "Backcourt" (yarı saha gerisi) bölge haritasına girmez ama saklanır.
BOLGE_ESLEME: dict[str, str] = {
    "Restricted Area": "POTA_ALTI",
    "In The Paint (Non-RA)": "BOYALI",
    "Mid-Range": "ORTA",
    "Left Corner 3": "SOL_KOSE3",
    "Right Corner 3": "SAG_KOSE3",
    "Above the Break 3": "KAVIS3",
    "Backcourt": "GERI_SAHA",
}


def bolge_onbellek_yolu(yil: int) -> Path:
    """Bir sezonun takım şut bölgesi önbellek dosya yolunu döndürür."""
    return yol_al("ham") / f"Bolge_{yil}.csv"


def bolge_yanitini_duzlestir(sozluk: dict) -> pd.DataFrame:
    """`LeagueDashTeamShotLocations` ham yanıtını uzun tabloya çevirir.

    Çıktı sütunları: TEAM_ID, BOLGE, FGM, FGA (her takım × bölge bir satır).
    """
    sonuc = sozluk["resultSets"]
    kategoriler = sonuc["headers"][0]["columnNames"]
    satirlar = []
    for satir in sonuc["rowSet"]:
        takim = satir[0]
        for i, ad in enumerate(kategoriler):
            if ad not in BOLGE_ESLEME:
                continue
            fgm, fga = satir[2 + 3 * i], satir[3 + 3 * i]
            satirlar.append(
                {"TEAM_ID": takim, "BOLGE": BOLGE_ESLEME[ad], "FGM": fgm or 0, "FGA": fga or 0}
            )
    df = pd.DataFrame(satirlar)
    if df.empty:
        raise ValueError("Şut bölgesi yanıtı boş")
    return df


def _bolge_istegi(yil: int, timeout: float) -> pd.DataFrame:
    """Tek sezonun takım şut bölgesi toplamlarını API'den çeker."""
    from nba_api.stats.endpoints import leaguedashteamshotlocations

    yanit = leaguedashteamshotlocations.LeagueDashTeamShotLocations(
        season=sezon_dizgesi(yil),
        season_type_all_star="Regular Season",
        distance_range="By Zone",
        per_mode_detailed="Totals",
        timeout=timeout,
    )
    return bolge_yanitini_duzlestir(yanit.get_dict())


def bolge_cek(yil: int) -> pd.DataFrame:
    """Bir sezonun takım × bölge şut tablosunu döndürür (önbellek öncelikli)."""
    return _onbellekli_cek(
        bolge_onbellek_yolu(yil),
        lambda timeout: _bolge_istegi(yil, timeout),
        f"{sezon_dizgesi(yil)} Bolge",
    )


def tum_bolgeleri_topla(bas: int, bit: int) -> pd.DataFrame:
    """`bas`..`bit` sezonlarının takım × bölge tablolarını SEZON_YIL ile birleştirir."""
    parcalar = []
    for yil in range(bas, bit + 1):
        df = bolge_cek(yil).copy()
        df.insert(0, "SEZON_YIL", yil)
        parcalar.append(df)
    return pd.concat(parcalar, ignore_index=True)


def bolge_ham_yolu() -> Path:
    """Birleşik şut bölgesi tablosunun ara dosya yolunu döndürür."""
    return yol_al("islenmis") / "bolge_ham.csv"


# --- Oyuncu şut koordinatları (K-037) ----------------------------------------------------

SUT_SUTUNLARI: list[str] = ["LOC_X", "LOC_Y", "SHOT_MADE_FLAG", "SHOT_ZONE_BASIC", "SHOT_TYPE"]


def sut_onbellek_yolu(oyuncu_id: int, yil: int) -> Path:
    """Bir oyuncu-sezonun şut koordinatı önbellek dosya yolunu döndürür."""
    dizin = yol_al("ham") / "sut"
    dizin.mkdir(parents=True, exist_ok=True)
    return dizin / f"{oyuncu_id}_{yil}.csv"


def _sut_istegi(oyuncu_id: int, yil: int, timeout: float) -> pd.DataFrame:
    """Tek oyuncu-sezonun normal sezon şut denemelerini (koordinatlı) API'den çeker."""
    from nba_api.stats.endpoints import shotchartdetail

    yanit = shotchartdetail.ShotChartDetail(
        team_id=0,
        player_id=oyuncu_id,
        season_nullable=sezon_dizgesi(yil),
        season_type_all_star="Regular Season",
        context_measure_simple="FGA",
        timeout=timeout,
    )
    df = yanit.get_data_frames()[0]
    if df.empty:
        raise ValueError(f"{oyuncu_id} {sezon_dizgesi(yil)}: şut tablosu boş")
    return df[SUT_SUTUNLARI]


def sut_cek(oyuncu_id: int, yil: int) -> pd.DataFrame:
    """Bir oyuncu-sezonun şut koordinatlarını döndürür (önbellek öncelikli)."""
    return _onbellekli_cek(
        sut_onbellek_yolu(oyuncu_id, yil),
        lambda timeout: _sut_istegi(oyuncu_id, yil, timeout),
        f"{oyuncu_id} {sezon_dizgesi(yil)} Sut",
    )


def tum_sutlari_topla(df: pd.DataFrame, oyuncu_sayisi: int) -> pd.DataFrame:
    """Harita oyuncularının oynadıkları tüm sezonların şutlarını tek tabloda birleştirir.

    Oyuncular `saha.harita_oyunculari` ile seçilir; çıktı sütunları PLAYER_ID, PLAYER_NAME,
    SEZON_YIL ve `SUT_SUTUNLARI`.
    """
    from src.saha import harita_oyunculari

    oyuncular = harita_oyunculari(df, oyuncu_sayisi)
    parcalar = []
    for r in oyuncular.itertuples():
        yillar = sorted(df.loc[(df.PLAYER_ID == r.PLAYER_ID) & (df.FGA > 0), "SEZON_YIL"].unique())
        for yil in yillar:
            sut = sut_cek(int(r.PLAYER_ID), int(yil)).copy()
            sut.insert(0, "SEZON_YIL", int(yil))
            sut.insert(0, "PLAYER_NAME", r.PLAYER_NAME)
            sut.insert(0, "PLAYER_ID", int(r.PLAYER_ID))
            parcalar.append(sut)
    return pd.concat(parcalar, ignore_index=True)


def oyuncu_sut_yolu() -> Path:
    """Harita oyuncularının birleşik şut tablosunun yolunu döndürür."""
    return yol_al("islenmis") / "oyuncu_sut.csv"


def takaslari_birlestir(df: pd.DataFrame) -> pd.DataFrame:
    """Aynı (PLAYER_ID, SEZON_YIL) için birden fazla satırı GP ağırlıklı ortalama ile birleştirir.

    GP toplanır, `TEAM_ABBREVIATION`/`TEAM_ID` son satırdan alınır (İskelet.md §8).
    Tekrar yoksa tablo değişmeden (kopya olarak) döner.
    """
    anahtar = ["PLAYER_ID", "SEZON_YIL"]
    if not df.duplicated(anahtar).any():
        return df.copy()
    sayisal = [
        c for c in df.select_dtypes("number").columns
        if c not in anahtar + ["TEAM_ID"] and c not in TOPLANAN_SUTUNLAR
    ]
    satirlar = []
    for _, grup in df.groupby(anahtar, sort=False):
        if len(grup) == 1:
            satirlar.append(grup.iloc[0])
            continue
        agirlik = grup["GP"].clip(lower=1)
        satir = grup.iloc[-1].copy()
        for sutun in sayisal:
            gecerli = grup[sutun].notna()
            if gecerli.any():
                satir[sutun] = (grup.loc[gecerli, sutun] * agirlik[gecerli]).sum() / agirlik[
                    gecerli
                ].sum()
        satir["GP"] = grup["GP"].sum()
        satirlar.append(satir)
    return pd.DataFrame(satirlar).reset_index(drop=True)


def sezonu_birlestir(base: pd.DataFrame, advanced: pd.DataFrame, yil: int) -> pd.DataFrame:
    """Bir sezonun Base ve Advanced tablolarını PLAYER_ID ile soldan birleştirir.

    Advanced'te eşleşmeyen oyuncuların Base satırı korunur, advanced sütunları NaN olur.
    """
    base = base.rename(columns=SUTUN_ESLEME)[BASE_SUTUNLAR]
    advanced = advanced.rename(columns=SUTUN_ESLEME)[ADVANCED_SUTUNLAR]
    advanced = advanced.drop_duplicates("PLAYER_ID", keep="last")
    birlesik = base.merge(advanced, on="PLAYER_ID", how="left", validate="many_to_one")
    birlesik.insert(3, "SEZON_YIL", yil)
    return birlesik


def tum_sezonlari_topla(bas: int, bit: int) -> pd.DataFrame:
    """`bas`..`bit` (dahil) sezonlarının Base + Advanced birleşik tablosunu döndürür.

    Başarısız sezonlar sonda bir tur daha denenir; yine başarısızsa RuntimeError fırlatılır.
    """
    basarisiz: list[tuple[int, str]] = []
    for yil in range(bas, bit + 1):
        for olcum in OLCUMLER:
            try:
                sezon_cek(yil, olcum)
            except Exception as hata:  # noqa: BLE001 — sonda tekrar denenir
                LOG.error("%s %s alınamadı: %s", sezon_dizgesi(yil), olcum, hata)
                basarisiz.append((yil, olcum))
    kalan = []
    for yil, olcum in basarisiz:
        try:
            sezon_cek(yil, olcum)
        except Exception as hata:  # noqa: BLE001 — listede raporlanır
            LOG.error("İkinci tur da başarısız: %s %s (%s)", sezon_dizgesi(yil), olcum, hata)
            kalan.append((yil, olcum))
    if kalan:
        raise RuntimeError(f"Çekilemeyen sezon/ölçümler: {kalan}")
    parcalar = [
        sezonu_birlestir(sezon_cek(yil, "Base"), sezon_cek(yil, "Advanced"), yil)
        for yil in range(bas, bit + 1)
    ]
    df = pd.concat(parcalar, ignore_index=True)
    df = takaslari_birlestir(df)
    return df.sort_values(["PLAYER_ID", "SEZON_YIL"]).reset_index(drop=True)


def ham_birlesik_yolu() -> Path:
    """Birleşik (hedefsiz) tablonun ara dosya yolunu döndürür."""
    return yol_al("islenmis") / "birlesik_ham.csv"


def main(argumanlar: list[str] | None = None) -> None:
    """Komut satırı: sezonları çeker; `--bas/--bit` yoksa config aralığının tamamı.

    Tam aralık çekildiğinde birleşik tablo `data/processed/birlesik_ham.csv` dosyasına yazılır.
    """
    ayar = ayarlari_yukle()["veri"]
    ayristirici = argparse.ArgumentParser(description=__doc__)
    ayristirici.add_argument("--bas", type=int, default=ayar["baslangic_yil"])
    ayristirici.add_argument("--bit", type=int, default=ayar["bitis_yil"])
    secenek = ayristirici.parse_args(argumanlar)
    df = tum_sezonlari_topla(secenek.bas, secenek.bit)
    LOG.info("%d-%d: %d satır birleştirildi", secenek.bas, secenek.bit, len(df))
    if secenek.bas == ayar["baslangic_yil"] and secenek.bit == ayar["bitis_yil"]:
        df.to_csv(ham_birlesik_yolu(), index=False)
        LOG.info("Yazıldı: %s", ham_birlesik_yolu())
        bolge = tum_bolgeleri_topla(secenek.bas, secenek.bit)
        bolge.to_csv(bolge_ham_yolu(), index=False)
        LOG.info("Yazıldı: %s (%d satır)", bolge_ham_yolu(), len(bolge))
        sut = tum_sutlari_topla(df, int(ayarlari_yukle()["oyuncu_harita"]["oyuncu_sayisi"]))
        sut.to_csv(oyuncu_sut_yolu(), index=False)
        LOG.info("Yazıldı: %s (%d şut)", oyuncu_sut_yolu(), len(sut))


if __name__ == "__main__":
    loglama_kur()
    main()
