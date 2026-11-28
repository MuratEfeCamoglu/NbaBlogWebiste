"""Duman testi: tüm src modülleri import edilebiliyor."""

from __future__ import annotations

import importlib

import pytest

MODULLER = ["ayarlar", "veri_topla", "lig", "oyuncu", "tipler", "verim_model",
           "web_sitesi", "saha"]


@pytest.mark.parametrize("ad", MODULLER)
def test_modul_import_ediliyor(ad: str) -> None:
    """Her modül hatasız import edilir."""
    importlib.import_module(f"src.{ad}")


def test_ayarlar_okunuyor() -> None:
    """config.yaml okunur ve zorunlu bölümleri içerir."""
    from src.ayarlar import ayarlari_yukle

    ayar = ayarlari_yukle()
    for bolum in ("veri", "filtre", "bolme", "lig", "oyuncu", "tipler", "verim", "site", "model"):
        assert bolum in ayar
    assert ayar["model"]["random_state"] == 42


def test_sentetik_veri_sozlesmesi(sentetik_veri) -> None:
    """Sentetik fixture benzersiz anahtar kuralına uyar."""
    assert not sentetik_veri.duplicated(["PLAYER_ID", "SEZON_YIL"]).any()


def test_sentetik_veri_tutarliligi(sentetik_veri) -> None:
    """Sentetik fixture atış tutarlılığını korur ve eksik/sıfır durumlarını içerir."""
    d = sentetik_veri
    assert (d.FGM <= d.FGA).all()
    assert (d.FG3M <= d.FG3A).all()
    assert (d.FG3A <= d.FGA).all()
    assert (d.FTM <= d.FTA).all()
    assert d.USG_PCT.isna().any()
    assert (d.FGA == 0).any()
    assert "HEDEF_PTS" not in d.columns
