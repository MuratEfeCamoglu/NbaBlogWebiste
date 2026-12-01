"""Gerçek veri sözleşmesi testleri (İskelet.md §3). Dosya yoksa başarısız olur."""

from __future__ import annotations

import pandas as pd
import pytest

from src.veri_topla import ham_birlesik_yolu

pytestmark = pytest.mark.veri

YOL = ham_birlesik_yolu()
ZORUNLU = [
    "PLAYER_ID", "PLAYER_NAME", "TEAM_ABBREVIATION", "SEZON_YIL", "AGE", "GP", "MIN",
    "PTS", "FGM", "FGA", "FG3M", "FG3A", "FTM", "FTA", "AST", "REB", "TOV", "USG_PCT", "TS_PCT",
]


@pytest.fixture(scope="module")
def veri() -> pd.DataFrame:
    """Gerçek oyuncu-sezon tablosu."""
    assert YOL.exists(), f"{YOL} yok — önce `make veri` çalıştırın"
    return pd.read_csv(YOL)


def test_benzersiz_anahtar(veri: pd.DataFrame) -> None:
    """(PLAYER_ID, SEZON_YIL) tekrar etmez."""
    assert not veri.duplicated(["PLAYER_ID", "SEZON_YIL"]).any()


def test_zorunlu_sutunlar(veri: pd.DataFrame) -> None:
    """Tüm zorunlu sütunlar mevcut."""
    eksik = [c for c in ZORUNLU if c not in veri.columns]
    assert not eksik, eksik


@pytest.mark.parametrize(
    ("sutun", "alt", "ust"),
    [("AGE", 18, 45), ("GP", 1, 85), ("MIN", 0, 48), ("USG_PCT", 0, 1), ("TS_PCT", 0, 1.5)],
)
def test_deger_araliklari(veri: pd.DataFrame, sutun: str, alt: float, ust: float) -> None:
    """Değerler sözleşmedeki aralıkta (NaN'lar hariç)."""
    degerler = veri[sutun].dropna()
    assert degerler.between(alt, ust).all(), degerler[~degerler.between(alt, ust)].head()


def test_pts_negatif_degil(veri: pd.DataFrame) -> None:
    """PTS ≥ 0 ve eksik değil."""
    assert veri["PTS"].notna().all()
    assert (veri["PTS"] >= 0).all()


def test_kimlik_ve_temel_sutunlar_eksiksiz(veri: pd.DataFrame) -> None:
    """Anahtar ve temel sütunlarda eksik değer yok."""
    for sutun in ["PLAYER_ID", "PLAYER_NAME", "SEZON_YIL", "AGE", "GP", "MIN"]:
        assert veri[sutun].notna().all(), sutun


def test_yil_kapsami(veri: pd.DataFrame) -> None:
    """2000-2025 aralığındaki 26 yılın her biri en az 350 satır içerir."""
    sayim = veri["SEZON_YIL"].value_counts()
    for yil in range(2000, 2026):
        assert sayim.get(yil, 0) >= 350, (yil, sayim.get(yil, 0))
    assert set(sayim.index) == set(range(2000, 2026))


def test_satir_sayisi(veri: pd.DataFrame) -> None:
    """Toplam satır sayısı 10.000-15.000 aralığında (CLAUDE.md Faz 1 DoD)."""
    assert 10_000 <= len(veri) <= 15_000


def test_pts_mac_basi_olcekte(veri: pd.DataFrame) -> None:
    """PerGame ölçeği: hiçbir oyuncu maç başı 40'tan fazla sayı ortalaması tutmaz."""
    assert veri["PTS"].max() < 40


@pytest.fixture(scope="module")
def lig_tablo(veri: pd.DataFrame) -> pd.DataFrame:
    """Gerçek veriden lig geneli sezon tablosu (SEZON_YIL indeksli)."""
    from src.lig import lig_sezon_tablosu

    return lig_sezon_tablosu(veri).set_index("SEZON_YIL")


@pytest.mark.parametrize(
    ("sutun", "alt", "ust"),
    [("FG3_PCT", 0.30, 0.40), ("TS_PCT", 0.50, 0.60), ("SUT_BASI", 0.9, 1.2), ("PTS_100", 95, 120)],
)
def test_lig_sezon_makullugu(lig_tablo: pd.DataFrame, sutun: str, alt: float, ust: float) -> None:
    """Her sezonun lig geneli değeri bilinen basketbol aralığında."""
    s = lig_tablo[sutun]
    assert s.between(alt, ust).all(), s[~s.between(alt, ust)]


def test_lig_par3_artiyor(lig_tablo: pd.DataFrame) -> None:
    """Üçlük atış payı 2025'te 2000'den yüksek (üçlük devrimi)."""
    assert lig_tablo.loc[2025, "PAR3"] > lig_tablo.loc[2000, "PAR3"]


@pytest.fixture(scope="module")
def bolge_tablo() -> pd.DataFrame:
    """Gerçek şut bölgesi verisinden sezon × bölge lig tablosu."""
    from src.saha import bolge_ham_oku, bolge_sezon_tablosu

    return bolge_sezon_tablosu(bolge_ham_oku())


def test_bolge_toplamlari_lig_ile_tutarli(bolge_tablo: pd.DataFrame, lig_tablo) -> None:
    """Bölge verisindeki şut ve üçlük denemeleri oyuncu verisinin lig toplamına %2 yakın."""
    fga = bolge_tablo.groupby("SEZON_YIL")["FGA"].sum()
    ucluk = bolge_tablo[bolge_tablo.BOLGE.isin(["KOSE3", "KAVIS3"])]
    fg3a = ucluk.groupby("SEZON_YIL")["FGA"].sum()
    assert ((fga / lig_tablo["FGA"] - 1).abs() < 0.02).all()
    assert ((fg3a / lig_tablo["FG3A"] - 1).abs() < 0.02).all()


def test_bolge_yil_kapsami_ve_makullugu(bolge_tablo: pd.DataFrame) -> None:
    """Her sezonda beş bölge var; pota altı isabeti orta mesafeninkinden yüksek."""
    assert (bolge_tablo.groupby("SEZON_YIL").size() == 5).all()
    assert bolge_tablo.SEZON_YIL.nunique() == 26
    p = bolge_tablo.pivot(index="SEZON_YIL", columns="BOLGE", values="FG_PCT")
    assert (p["POTA_ALTI"] > p["ORTA"]).all()
    assert p["ORTA"].between(0.33, 0.45).all() and p["KOSE3"].between(0.33, 0.45).all()


def test_oyuncu_sutlari_istatistikle_tutarli(veri: pd.DataFrame) -> None:
    """Harita oyuncularının sezon başına şut kaydı sayısı FGA × GP'ye %3 yakın.

    Şutlar ana aralıktan önceki sezonları da içerir (K-046); bu sezonların FGA × GP değeri
    `birlesik_erken.csv`'den gelir. Şut koordinatları kısa çizginin kapandığı sezondan başlar.
    """
    from src.ayarlar import ayarlari_yukle
    from src.saha import harita_oyunculari, oyuncu_sut_oku
    from src.veri_topla import islenmis_yolu

    ayar = ayarlari_yukle()
    n = int(ayar["oyuncu_harita"]["oyuncu_sayisi"])
    secilen = harita_oyunculari(veri, n)
    sut = oyuncu_sut_oku()
    assert set(sut["PLAYER_ID"]) == set(secilen["PLAYER_ID"])
    assert sut["SEZON_YIL"].min() == int(ayar["dogal_deney"]["kisa_cizgi"][1]) + 1
    kayit = sut.groupby(["PLAYER_ID", "SEZON_YIL"]).size()
    erken = pd.read_csv(islenmis_yolu("birlesik_erken"))
    v = pd.concat([veri, erken], ignore_index=True).set_index(["PLAYER_ID", "SEZON_YIL"])
    beklenen = (v["FGA"] * v["GP"]).loc[kayit.index]
    oran = kayit / beklenen
    # Satırlar 1 ondalığa yuvarlanmış maç başı değerlerden geldiği için küçük sapma beklenir.
    assert ((oran - 1).abs() < 0.03).all(), oran[(oran - 1).abs() >= 0.03]


def test_erken_oyuncu_sezonlari_sozlesmeye_uyar() -> None:
    """Ana aralıktan önceki oyuncu-sezonlar (K-046) aynı sözleşmeye uyar: zorunlu sütunlar,
    benzersiz anahtar, her sezon en az 350 satır ve yalnızca ana aralıktan önceki sezonlar."""
    from src.ayarlar import ayarlari_yukle
    from src.veri_topla import islenmis_yolu

    v = ayarlari_yukle()["veri"]
    erken = pd.read_csv(islenmis_yolu("birlesik_erken"))
    assert not [c for c in ZORUNLU if c not in erken.columns]
    assert not erken.duplicated(["PLAYER_ID", "SEZON_YIL"]).any()
    sayim = erken["SEZON_YIL"].value_counts()
    assert set(sayim.index) == set(range(int(v["oyuncu_erken_baslangic_yil"]),
                                         int(v["baslangic_yil"])))
    assert (sayim >= 350).all(), sayim


# --- Takım toplamları, mesafe dilimleri, tüm oyuncuların bölgeleri (K-040 – K-043) ----------

# NBA'deki takım sayısı (genişlemeler: 1980 Dallas; 1988 Charlotte, Miami; 1989 Minnesota,
# Orlando; 1995 Toronto, Vancouver; 2004 Charlotte Bobcats).
TAKIM_SAYISI = {1979: 22, 1980: 23, 1988: 25, 1989: 27, 1995: 29, 2004: 30}


@pytest.fixture(scope="module")
def takim() -> pd.DataFrame:
    """Gerçek takım × sezon toplamları (takim_ham.csv)."""
    from src.veri_topla import takim_ham_yolu

    assert takim_ham_yolu().exists(), "takim_ham.csv yok — önce `make veri` çalıştırın"
    return pd.read_csv(takim_ham_yolu())


@pytest.fixture(scope="module")
def takim_lig(takim: pd.DataFrame) -> pd.DataFrame:
    """Takım toplamlarından lig tarihçesi (SEZON_YIL indeksli)."""
    from src.lig import takim_lig_tablosu

    return takim_lig_tablosu(takim).set_index("SEZON_YIL")


def test_takim_sayilari_ve_kapsam(takim: pd.DataFrame) -> None:
    """1979-2025 her sezon var; takım sayıları ligin genişleme tarihçesiyle aynı; (takım, sezon)
    benzersiz; takım başına maç en çok 82."""
    sayim = takim.groupby("SEZON_YIL").size()
    assert list(sayim.index) == list(range(1979, 2026))
    # 1995-2003 arası 29 takım: 2002-03 ve 2003-04'te Charlotte yoktu (Hornets New Orleans'a
    # taşındı, Bobcats 2004-05'te geldi).
    beklenen = pd.Series(TAKIM_SAYISI).reindex(sayim.index).ffill()
    assert (sayim == beklenen).all(), sayim[sayim != beklenen]
    assert not takim.duplicated(["TEAM_ID", "SEZON_YIL"]).any()
    assert takim["GP"].between(1, 82).all()


def test_takim_denemeleri_yalniz_ilk_uc_sezonda_eksik(takim: pd.DataFrame) -> None:
    """API 1979-80 → 1981-82 için deneme (FGA, FG3A) vermez; sonrası eksiksiz, isabetler hep var."""
    eksik = sorted(takim.loc[takim["FGA"].isna(), "SEZON_YIL"].unique())
    assert eksik == [1979, 1980, 1981]
    sonra = takim[takim["SEZON_YIL"] >= 1982]
    assert sonra[["FGA", "FG3A"]].notna().all().all()
    assert takim[["FGM", "FG3M", "FTA", "OREB", "TOV", "PTS"]].notna().all().all()


def test_oyuncu_toplami_takim_toplamina_yakin(veri: pd.DataFrame, takim_lig: pd.DataFrame) -> None:
    """Şut ve sayı toplamlarında oyuncu satırları resmi takım toplamına %0,5 yakın; top kayıpları
    ise takıma yazılan kayıplar (ör. 24 saniye ihlali) yüzünden oyuncu toplamında hiçbir sezon
    takım toplamından fazla değil."""
    from src.lig import lig_sezon_tablosu, toplam_karsilastirma

    k = toplam_karsilastirma(lig_sezon_tablosu(veri), takim_lig.reset_index())
    for sutun in ("FARK_FGA", "FARK_FG3A", "FARK_FTA", "FARK_PTS"):
        assert (k[sutun].abs() < 0.005).all(), (sutun, k[sutun].abs().max())
    assert (k["FARK_TOV"] < 0.001).all(), k["FARK_TOV"].max()


def test_formul_hucumu_resmi_hucuma_yakin(takim_lig: pd.DataFrame) -> None:
    """Formülle hesaplanan hücum sayısı NBA'in resmi hücum sayısından en çok %3 farklı."""
    from src.lig import hucum_karsilastirma
    from src.veri_topla import islenmis_yolu

    h = hucum_karsilastirma(takim_lig.reset_index(), pd.read_csv(islenmis_yolu("takim_gelismis")))
    assert h["SEZON_YIL"].nunique() == 26
    assert (h["FARK"].abs() < 0.03).all(), h[["SEZON_YIL", "FARK"]]


def test_takim_lig_makullugu(takim_lig: pd.DataFrame) -> None:
    """1982-83'ten beri lig 3P% 0,20-0,40, PAR3 0,02-0,45, tempo 85-110 hücum; kısa çizgi
    sezonunda (1994-95) üçlük payı arttı, geri dönüşte (1997-98) düştü."""
    t = takim_lig.loc[1982:]
    assert t["FG3_PCT"].between(0.20, 0.40).all()
    assert t["PAR3"].between(0.02, 0.45).all()
    assert t["TEMPO"].between(85, 110).all()
    assert takim_lig.loc[1994, "PAR3"] > takim_lig.loc[1993, "PAR3"]
    assert takim_lig.loc[1997, "PAR3"] < takim_lig.loc[1996, "PAR3"]


def test_mesafe_dilimleri_takim_toplamina_esit(takim_lig: pd.DataFrame) -> None:
    """Mesafe dilimlerinin toplam denemesi her sezon takım toplamına %1 yakın; dilimler bölge
    verisinin ilk sezonundan (kısa çizgi dahil, mesafe geometriktir) son sezona kadar var."""
    from src.ayarlar import ayarlari_yukle
    from src.saha import mesafe_sezon_tablosu
    from src.veri_topla import islenmis_yolu

    v = ayarlari_yukle()["veri"]
    m = mesafe_sezon_tablosu(pd.read_csv(islenmis_yolu("mesafe_ham")))
    oran = m.groupby("SEZON_YIL")["FGA"].sum() / takim_lig["FGA"]
    oran = oran.dropna()
    assert len(oran) == int(v["bitis_yil"]) - int(v["bolge_baslangic_yil"]) + 1
    assert ((oran - 1).abs() < 0.01).all(), oran


def test_oyuncu_bolgeleri_istatistikle_tutarli(veri: pd.DataFrame) -> None:
    """Oyuncu-sezon başına tek satır (bölge başına); en az 200 denemeli oyuncu-sezonlarda bölge
    toplamı FGA × GP'ye %3 yakın."""
    from src.veri_topla import islenmis_yolu

    ob = pd.read_csv(islenmis_yolu("oyuncu_bolge_ham"))
    assert not ob.duplicated(["PLAYER_ID", "SEZON_YIL", "BOLGE"]).any()
    toplam = ob.groupby(["PLAYER_ID", "SEZON_YIL"])["FGA"].sum()
    v = veri.set_index(["PLAYER_ID", "SEZON_YIL"])
    beklenen = (v["FGA"] * v["GP"])
    ortak = toplam.index.intersection(beklenen.index)
    buyuk = beklenen.loc[ortak] >= 200
    oran = toplam.loc[ortak][buyuk] / beklenen.loc[ortak][buyuk]
    assert len(oran) > 5000
    assert ((oran - 1).abs() < 0.03).all(), oran[(oran - 1).abs() >= 0.03]
