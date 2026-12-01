"""Notebook çıktı testleri: `make notebook` sonrası rapor dosyaları ve çalıştırılmış notebook."""

from __future__ import annotations

import json

import nbformat
import pytest

from src.ayarlar import KOK_DIZIN

# Notebook'un `sekil_kaydet` ile reports/figures altına yazdığı grafikler.
SEKILLER = [
    "sut_basi.png", "lig_par3.png", "lig_verim.png", "hacim.png", "par3_dagilim.png",
    "tip_paylari.png", "shap_ts.png", "shap_fg2.png", "kismi_par3.png", "karsi_olgusal.png",
    "saha_pay.png", "saha_sut_basi.png", "saha_paylar.png", "oyuncu_sut_haritalari.png",
    "toplam_karsilastirma.png", "tarihce.png", "dogal_deney.png", "mesafe_ayristirma.png",
    "oyuncu_bolgeleri.png",
]
# Sitenin (`anlati_kontrol`, yer tutucular) bulgular.json'dan okuduğu anahtarlar.
BULGU_ANAHTARLARI = ["esik_ust_yil", "iki_esit_ustun_yillar", "satir", "oyuncu_sezon_filtreli",
                     "bolge_pay_ilk", "bolge_pay_son", "orta_ikilik_ilk", "orta_ikilik_son",
                     "harita_oyuncu_sayisi", "harita_iki_donemli", "harita_orta_azalan",
                     "tarihce_fga_ilk_yil", "tarihce_ustun_yil", "hucum_fark_min",
                     "tov_hep_eksik", "orta_oyuncu_ilk", "orta_ucluk_kesisim_yili",
                     "tip_orta_azalan"]


@pytest.mark.rapor
def test_notebook_ciktilari() -> None:
    """Sitenin okuduğu rapor dosyaları dolu, notebook baştan sona hatasız çalışmış, grafikler
    yazılmış, bulgular.json beklenen anahtarları içeriyor ve PAR3 artmış."""
    r = KOK_DIZIN / "reports"
    for ad in ["lig_sezon.csv", "hacim.csv", "donem_liderleri.csv", "tipler.json",
               "verim_metrikler.json", "karsi_olgusal.json", "bulgular.json",
               "bolge_sezon.csv", "bolge_donem.csv", "harita_oyunculari.csv",
               "oyuncu_bolge.csv", "oyuncu_sut_ornek.csv", "lig_tarihce.csv",
               "toplam_karsilastirma.csv", "hucum_karsilastirma.csv", "dogal_deney.json",
               "takim_artis_paylari.csv", "kisa_cizgi_takimlar.csv", "kisa_cizgi_pencere.csv",
               "mesafe_sezon.csv", "iki_sayilik_ayristirma.json", "orta_mesafe_oyuncu.csv",
               "bolge_erken_sezon.csv"]:
        assert (r / ad).stat().st_size > 0
    nb = nbformat.read(KOK_DIZIN / "notebooks/ucluk_devrimi.ipynb", as_version=4)
    kod = [h for h in nb.cells if h.cell_type == "code"]
    assert kod
    assert all(h.execution_count is not None for h in kod)
    assert not any(o.get("output_type") == "error" for h in kod for o in h.outputs)
    b = json.loads((r / "bulgular.json").read_text(encoding="utf-8"))
    assert b["par3_son"] > b["par3_ilk"]
    eksik = [a for a in BULGU_ANAHTARLARI if a not in b]
    assert not eksik, f"bulgular.json'da eksik anahtarlar: {eksik}"
    sekil = r / "figures"
    for ad in SEKILLER:
        assert (sekil / ad).stat().st_size > 0, ad
