"""veri_topla birim testleri: önbellek, birleştirme ve takas birleştirme (ağ yok)."""

from __future__ import annotations

import pandas as pd
import pytest

from src import veri_topla


def test_sezon_dizgesi() -> None:
    """Sezon dizgesi nba_api biçimindedir."""
    assert veri_topla.sezon_dizgesi(2000) == "2000-01"
    assert veri_topla.sezon_dizgesi(2009) == "2009-10"
    assert veri_topla.sezon_dizgesi(2025) == "2025-26"


def test_onbellek_varsa_api_cagrilmaz(tmp_path, monkeypatch) -> None:
    """Önbellek dosyası varsa API isteği yapılmaz."""
    dosya = tmp_path / "Base_2010.csv"
    pd.DataFrame({"PLAYER_ID": [1], "PTS": [10.0]}).to_csv(dosya, index=False)
    monkeypatch.setattr(veri_topla, "onbellek_yolu", lambda yil, olcum: dosya)

    def api_yasak(*args, **kwargs):
        raise AssertionError("API çağrılmamalıydı")

    monkeypatch.setattr(veri_topla, "_api_istegi", api_yasak)
    df = veri_topla.sezon_cek(2010, "Base")
    assert df["PTS"].tolist() == [10.0]


def test_api_basarisizsa_geri_cekilip_hata_firlatir(tmp_path, monkeypatch) -> None:
    """Tüm denemeler başarısızsa hata fırlatılır ve önbellek yazılmaz."""
    dosya = tmp_path / "Base_2010.csv"
    monkeypatch.setattr(veri_topla, "onbellek_yolu", lambda yil, olcum: dosya)
    monkeypatch.setattr(veri_topla.time, "sleep", lambda sn: None)
    sayac = {"n": 0}

    def hatali(*args, **kwargs):
        sayac["n"] += 1
        raise TimeoutError("zaman aşımı")

    monkeypatch.setattr(veri_topla, "_api_istegi", hatali)
    with pytest.raises(TimeoutError):
        veri_topla.sezon_cek(2010, "Base")
    assert sayac["n"] == 5
    assert not dosya.exists()


def test_takaslar_gp_agirlikli_birlesir() -> None:
    """Aynı oyuncu-sezonun iki satırı GP ağırlıklı ortalamayla tek satıra iner."""
    df = pd.DataFrame(
        {
            "PLAYER_ID": [7, 7, 8],
            "SEZON_YIL": [2015, 2015, 2015],
            "TEAM_ABBREVIATION": ["BOS", "LAL", "MIA"],
            "GP": [30, 10, 50],
            "PTS": [10.0, 20.0, 5.0],
        }
    )
    sonuc = veri_topla.takaslari_birlestir(df).set_index("PLAYER_ID")
    assert len(sonuc) == 2
    assert sonuc.loc[7, "GP"] == 40
    assert sonuc.loc[7, "PTS"] == pytest.approx(12.5)
    assert sonuc.loc[7, "TEAM_ABBREVIATION"] == "LAL"


def test_advanced_eslesmeyen_base_satiri_korunur() -> None:
    """Advanced'te olmayan oyuncu Base satırıyla kalır, advanced sütunları NaN."""
    base = pd.DataFrame({c: [1, 2] for c in veri_topla.BASE_SUTUNLAR})
    base["PLAYER_ID"] = [1, 2]
    adv = pd.DataFrame({c: [0.2] for c in veri_topla.ADVANCED_SUTUNLAR})
    adv["PLAYER_ID"] = [1]
    sonuc = veri_topla.sezonu_birlestir(base, adv, 2010)
    assert len(sonuc) == 2
    assert sonuc.loc[sonuc.PLAYER_ID == 2, "USG_PCT"].isna().all()
    assert (sonuc["SEZON_YIL"] == 2010).all()


def test_bolge_yaniti_duzlesir_kose_toplami_alinmaz() -> None:
    """Ham bölge yanıtı uzun tabloya iner; "Corner 3" (sol + sağ toplamı) çift sayılmaz."""
    sozluk = {"resultSets": {
        "headers": [{"columnNames": ["Restricted Area", "Left Corner 3", "Corner 3"]}, {}],
        "rowSet": [[1, "A", 10, 20, 0.5, 3, 9, 0.33, 3, 9, 0.33]],
    }}
    df = veri_topla.bolge_yanitini_duzlestir(sozluk)
    assert df.to_dict("records") == [
        {"TEAM_ID": 1, "BOLGE": "POTA_ALTI", "FGM": 10, "FGA": 20},
        {"TEAM_ID": 1, "BOLGE": "SOL_KOSE3", "FGM": 3, "FGA": 9},
    ]


def test_konum_yaniti_kimlik_sutunlariyla_duzlesir() -> None:
    """columnsToSkip kadar kimlik sütunu atlanır; istenen kimlikler ve eşlenen kategoriler kalır,
    boş (None) değerler 0 olur."""
    sozluk = {"resultSets": {
        "headers": [
            {"columnsToSkip": 3, "columnNames": ["Mid-Range", "Corner 3", "Backcourt"]},
            {"columnNames": ["PLAYER_ID", "PLAYER_NAME", "TEAM_ID", "FGM", "FGA", "FG_PCT"]},
        ],
        "rowSet": [[5, "Ad", 9, 4, 10, 0.4, 2, 5, 0.4, None, None, None]],
    }}
    df = veri_topla.konum_yanitini_duzlestir(
        sozluk, {"Mid-Range": "ORTA", "Backcourt": "GERI_SAHA"}, "BOLGE", ["PLAYER_ID", "TEAM_ID"])
    assert df.to_dict("records") == [
        {"PLAYER_ID": 5, "TEAM_ID": 9, "BOLGE": "ORTA", "FGM": 4, "FGA": 10},
        {"PLAYER_ID": 5, "TEAM_ID": 9, "BOLGE": "GERI_SAHA", "FGM": 0, "FGA": 0},
    ]


def test_takim_tablosu_hazirla_eksik_denemeyi_nan_yapar() -> None:
    """YEAR → SEZON_YIL; aralık dışı atılır; FGA = 0 (kayıt yok) satırında FGA ve FG3A NaN."""
    ham = pd.DataFrame({c: [0, 0, 0] for c in veri_topla.TAKIM_SUTUNLARI if c != "SEZON_YIL"})
    ham["YEAR"] = ["1978-79", "1980-81", "1990-91"]
    ham["TEAM_ID"] = [1, 1, 1]
    ham["FGA"] = [0, 0, 7000]
    ham["FG3A"] = [0, 0, 300]
    ham["FG3M"] = [0, 10, 100]
    t = veri_topla.takim_tablosu_hazirla(ham, 1979, 2025)
    assert list(t["SEZON_YIL"]) == [1980, 1990]
    assert t["FGA"].isna().tolist() == [True, False]
    assert t["FG3A"].isna().tolist() == [True, False]
    assert t.loc[0, "FG3M"] == 10
