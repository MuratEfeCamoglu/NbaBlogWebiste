"""Notebook çıktı testleri: `make notebook` sonrası rapor dosyaları ve çalıştırılmış notebook."""

from __future__ import annotations

import json

import nbformat
import pytest

from src.ayarlar import KOK_DIZIN


@pytest.mark.rapor
def test_notebook_ciktilari() -> None:
    """Sitenin okuduğu rapor dosyaları dolu, notebook hatasız çalışmış, PAR3 artmış."""
    r = KOK_DIZIN / "reports"
    for ad in ["lig_sezon.csv", "hacim.csv", "donem_liderleri.csv", "tipler.json",
               "verim_metrikler.json", "karsi_olgusal.json", "bulgular.json"]:
        assert (r / ad).stat().st_size > 0
    nb = nbformat.read(KOK_DIZIN / "notebooks/ucluk_devrimi.ipynb", as_version=4)
    kod = [h for h in nb.cells if h.cell_type == "code"]
    assert all(h.get("outputs") is not None for h in kod)
    assert not any(o.get("output_type") == "error" for h in kod for o in h.outputs)
    b = json.loads((r / "bulgular.json").read_text(encoding="utf-8"))
    assert b["par3_son"] > b["par3_ilk"]
