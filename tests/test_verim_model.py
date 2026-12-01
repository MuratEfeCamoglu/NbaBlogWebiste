"""src/verim_model.py testleri: küçük sentetik veri ve küçük ızgarayla, gerçek veri olmadan."""

from __future__ import annotations

import copy
import json
import logging

import numpy as np
import pandas as pd
import pytest

from src import verim_model as vm
from src.ayarlar import ayarlari_yukle
from src.oyuncu import oyuncu_oznitelikleri
from src.verim_model import (
    KISMI_IZGARA,
    baseline_tahminleri,
    karsi_olgusal,
    kismi_bagimlilik,
    lgbm_ayarla,
    metrikler,
    model_verisi,
    oznitelikleri_dogrula,
    shap_onemleri,
    tum_veride_egit,
    verim_calistir,
    zamansal_bol,
)

OZN = ["PAR3", "FTR", "USG_PCT", "AST_PCT", "REB_PCT", "AGE", "MIN", "SEZON_YIL"]
BOLME = {"egitim_son_yil": 2019, "dogrulama_yillari": [2020, 2022], "test_yillari": [2023, 2025]}
IZGARA = {"num_leaves": [7, 15], "learning_rate": [0.1], "n_estimators": 300, "early_stopping": 20}


def _ham_veri(
    oyuncu_yil: int = 40, gurultu: float = 0.005, tohum: int = 0, rastgele_hedef: bool = False
) -> pd.DataFrame:
    """Ham ana tablo biçiminde sentetik veri: TS_PCT = 0.5 + 0.1·PAR3 + gürültü.

    Her sezonda (2000-2025) `oyuncu_yil` satır vardır; tümü filtreyi geçer.
    rastgele_hedef=True ise TS_PCT öznitelikten bağımsız saf gürültüdür.
    """
    rng = np.random.default_rng(tohum)
    yillar = np.repeat(np.arange(2000, 2026), oyuncu_yil)
    n = len(yillar)
    fga = rng.uniform(5, 15, n)
    par3 = rng.uniform(0, 0.6, n)
    fg3a = fga * par3
    fg3m = fg3a * rng.uniform(0.3, 0.4, n)
    fgm = fg3m + (fga - fg3a) * rng.uniform(0.4, 0.55, n)
    ts = 0.5 + 0.1 * par3 + rng.normal(0, gurultu, n)
    if rastgele_hedef:
        ts = rng.uniform(0.45, 0.65, n)
    return pd.DataFrame(
        {
            "PLAYER_ID": np.arange(n),
            "PLAYER_NAME": [f"Oyuncu {i}" for i in range(n)],
            "SEZON_YIL": yillar,
            "GP": rng.integers(20, 83, n),
            "MIN": rng.uniform(12, 36, n),
            "AGE": rng.integers(19, 37, n).astype(float),
            "FGA": fga,
            "FGM": fgm,
            "FG3A": fg3a,
            "FG3M": fg3m,
            "FTA": fga * rng.uniform(0.1, 0.4, n),
            "BLK": rng.uniform(0, 2, n),
            "USG_PCT": rng.uniform(0.1, 0.35, n),
            "AST_PCT": rng.uniform(0.05, 0.35, n),
            "REB_PCT": rng.uniform(0.03, 0.2, n),
            "TS_PCT": ts,
        }
    )


def _hazir(**kwargs) -> pd.DataFrame:
    """Öznitelikleri eklenmiş sentetik veri."""
    return oyuncu_oznitelikleri(_ham_veri(**kwargs))


def _ayar(hedefler: list[str]) -> dict:
    """config.yaml kopyası: küçük ızgara ve verilen hedeflerle."""
    ayar = copy.deepcopy(ayarlari_yukle())
    ayar["verim"]["hedefler"] = hedefler
    ayar["verim"]["lgbm"] = dict(IZGARA)
    return ayar


def test_bolme_ayrik() -> None:
    """Üç kümenin yılları ayrıktır; doğrulama 2020-2022, test 2023-2025 tamdır."""
    egitim, dog, test = zamansal_bol(_hazir(oyuncu_yil=3), BOLME)
    ye, yd, yt = set(egitim.SEZON_YIL), set(dog.SEZON_YIL), set(test.SEZON_YIL)
    assert ye == set(range(2000, 2020))
    assert yd == {2020, 2021, 2022}
    assert yt == {2023, 2024, 2025}
    assert not (ye & yd) and not (ye & yt) and not (yd & yt)


def test_hedef_nan_atilir() -> None:
    """FG2_PCT NaN satırları model_verisi'nde yoktur; öznitelik NaN'ları kalır."""
    d = _hazir(oyuncu_yil=3)
    d.loc[[0, 4, 9], "FG2_PCT"] = np.nan
    d.loc[[1, 2], "USG_PCT"] = np.nan
    X, y = model_verisi(d, "FG2_PCT", OZN)
    assert len(X) == len(y) == len(d) - 3
    assert y.notna().all()
    assert list(X.columns) == OZN
    assert X["USG_PCT"].isna().sum() == 2


def test_ridge_nan_ozniteliklerle_calisir() -> None:
    """USG_PCT NaN içeren eğitim/değerlendirme setinde ridge tahminleri NaN içermez."""
    egitim, dog, _ = zamansal_bol(_hazir(), BOLME)
    egitim = egitim.copy()
    dog = dog.copy()
    egitim.loc[egitim.index[::7], "USG_PCT"] = np.nan
    dog.loc[dog.index[::5], "USG_PCT"] = np.nan
    t = baseline_tahminleri(egitim, dog, "TS_PCT", OZN, [0.1, 1, 10], 42)
    assert set(t) == {"sezon_ortalamasi", "ridge"}
    assert len(t["ridge"]) == len(dog)
    assert not np.isnan(t["ridge"]).any()
    # sezon_ortalamasi: eğitim setinin genel ortalaması
    assert np.allclose(t["sezon_ortalamasi"], egitim["TS_PCT"].mean())


def test_lgbm_sentetik_iliskiyi_ogrenir() -> None:
    """TS = 0.5 + 0.1·PAR3 + gürültü: LightGBM doğrulama MAE'si ortalamanınkinden küçük."""
    egitim, dog, _ = zamansal_bol(_hazir(), BOLME)
    model, param = lgbm_ayarla(egitim, dog, "TS_PCT", OZN, IZGARA, 42)
    assert set(param) == {"num_leaves", "learning_rate", "best_iteration", "dog_mae"}
    assert param["num_leaves"] in IZGARA["num_leaves"]
    assert 1 <= param["best_iteration"] <= IZGARA["n_estimators"]
    _, y = model_verisi(dog, "TS_PCT", OZN)
    base = baseline_tahminleri(egitim, dog, "TS_PCT", OZN, [1.0], 42)
    ort_mae = metrikler(y, base["sezon_ortalamasi"])["MAE"]
    assert param["dog_mae"] < ort_mae
    assert param["dog_mae"] == pytest.approx(metrikler(y, model.predict(dog[OZN]))["MAE"])


def test_metrikler() -> None:
    """MAE, RMSE ve R2 bilinen değerleri verir."""
    m = metrikler(pd.Series([1.0, 2.0, 3.0]), np.array([1.0, 2.0, 5.0]))
    assert m["MAE"] == pytest.approx(2 / 3)
    assert m["RMSE"] == pytest.approx(np.sqrt(4 / 3))
    assert m["R2"] == pytest.approx(1 - 4 / 2)


def test_test_bayragi_farkli_parametreyi_reddeder(tmp_path) -> None:
    """İlk çağrı bayrağı yazar, aynı parametre geçer, farklı num_leaves RuntimeError verir."""
    egitim, dog, test = zamansal_bol(_hazir(), BOLME)
    model, param = lgbm_ayarla(egitim, dog, "TS_PCT", OZN, IZGARA, 42)
    bayrak = tmp_path / "test_kullanildi.flag"
    ilk = vm.test_degerlendir(model, param, test, "TS_PCT", OZN, bayrak)
    assert set(ilk) == {"MAE", "RMSE", "R2"}
    kayit = json.loads(bayrak.read_text(encoding="utf-8"))
    assert kayit == {
        "TS_PCT": {
            "num_leaves": param["num_leaves"],
            "learning_rate": param["learning_rate"],
            "best_iteration": param["best_iteration"],
        }
    }
    ikinci = vm.test_degerlendir(model, param, test, "TS_PCT", OZN, bayrak)
    assert ikinci == pytest.approx(ilk)
    farkli = {**param, "num_leaves": param["num_leaves"] + 1}
    with pytest.raises(RuntimeError):
        vm.test_degerlendir(model, farkli, test, "TS_PCT", OZN, bayrak)
    assert json.loads(bayrak.read_text(encoding="utf-8")) == kayit


def test_test_bayragi_best_iteration_farkini_kabul_eder(tmp_path) -> None:
    """Aynı num_leaves/learning_rate, farklı best_iteration (başka makinede erken durdurma)
    reddedilmez ve bayraktaki kayıt değişmez."""
    egitim, dog, test = zamansal_bol(_hazir(), BOLME)
    model, param = lgbm_ayarla(egitim, dog, "TS_PCT", OZN, IZGARA, 42)
    bayrak = tmp_path / "test_kullanildi.flag"
    ilk = vm.test_degerlendir(model, param, test, "TS_PCT", OZN, bayrak)
    kayit = json.loads(bayrak.read_text(encoding="utf-8"))
    kaymis = {**param, "best_iteration": param["best_iteration"] + 7}
    ikinci = vm.test_degerlendir(model, kaymis, test, "TS_PCT", OZN, bayrak)
    assert ikinci == pytest.approx(ilk)
    assert json.loads(bayrak.read_text(encoding="utf-8")) == kayit


def test_test_bayragi_yeni_hedef_eklenir(tmp_path) -> None:
    """Bayrakta olmayan hedef eklenir, mevcut hedefin kaydı korunur."""
    egitim, dog, test = zamansal_bol(_hazir(), BOLME)
    model, param = lgbm_ayarla(egitim, dog, "TS_PCT", OZN, IZGARA, 42)
    bayrak = tmp_path / "test_kullanildi.flag"
    vm.test_degerlendir(model, param, test, "TS_PCT", OZN, bayrak)
    vm.test_degerlendir(model, param, test, "FG2_PCT", OZN, bayrak)
    kayit = json.loads(bayrak.read_text(encoding="utf-8"))
    assert set(kayit) == {"TS_PCT", "FG2_PCT"}
    assert kayit["TS_PCT"] == kayit["FG2_PCT"]


def test_karsi_olgusal_kirpilir() -> None:
    """PAR3 + artış [0, 1] aralığına kırpılır; FARK = TAHMIN_YENI - TAHMIN."""
    d = _hazir()
    model = tum_veride_egit(
        d, "TS_PCT", OZN, {"num_leaves": 7, "learning_rate": 0.1, "best_iteration": 50}, 42
    )
    satirlar = d.head(2).copy()
    satirlar["PAR3"] = [0.95, 0.2]
    k = karsi_olgusal(model, satirlar, OZN, 0.10)
    assert list(k.columns) == [
        "PLAYER_ID", "PLAYER_NAME", "SEZON_YIL", "PAR3", "PAR3_YENI", "TAHMIN", "TAHMIN_YENI",
        "FARK",
    ]
    assert k["PLAYER_ID"].tolist() == satirlar["PLAYER_ID"].tolist()
    assert k["PAR3_YENI"].iloc[0] == 1.0
    assert k["PAR3_YENI"].iloc[1] == pytest.approx(0.3)
    assert np.allclose(k["FARK"], k["TAHMIN_YENI"] - k["TAHMIN"])
    assert satirlar["PAR3"].tolist() == [0.95, 0.2]  # girdi değişmez


def test_kismi_bagimlilik_monoton_sentetik() -> None:
    """Sentetik ilişkide PAR3 kısmi bağımlılığı ızgara boyunca genel olarak artar."""
    d = _hazir()
    model = tum_veride_egit(
        d, "TS_PCT", OZN, {"num_leaves": 7, "learning_rate": 0.1, "best_iteration": 100}, 42
    )
    X, _ = model_verisi(d, "TS_PCT", OZN)
    k = kismi_bagimlilik(model, X, "PAR3", KISMI_IZGARA)
    assert list(k.columns) == ["DEGER", "ORT_TAHMIN"]
    assert np.allclose(k["DEGER"], KISMI_IZGARA)
    assert k["ORT_TAHMIN"].iloc[-1] > k["ORT_TAHMIN"].iloc[0]
    assert KISMI_IZGARA[0] == 0.0 and KISMI_IZGARA[-1] == 0.8 and len(KISMI_IZGARA) == 17


def test_shap_onemleri_azalan() -> None:
    """SHAP önemleri azalan sıralıdır; sentetik ilişkide PAR3 en önemlisidir."""
    d = _hazir()
    model = tum_veride_egit(
        d, "TS_PCT", OZN, {"num_leaves": 7, "learning_rate": 0.1, "best_iteration": 100}, 42
    )
    X, _ = model_verisi(d, "TS_PCT", OZN)
    s = shap_onemleri(model, X, n=300, random_state=42)
    assert list(s.columns) == ["OZNITELIK", "ORT_ABS_SHAP"]
    assert set(s["OZNITELIK"]) == set(OZN)
    assert s["ORT_ABS_SHAP"].is_monotonic_decreasing
    assert s["OZNITELIK"].iloc[0] == "PAR3"


def test_yasak_oznitelik_reddedilir() -> None:
    """Hedefi doğrudan içeren sütunlar ve hedeflerin kendisi öznitelik olamaz."""
    oznitelikleri_dogrula(OZN, ["TS_PCT", "FG2_PCT"])
    for yasak in ["EFG_PCT", "PTS", "FGM", "FG3M", "TS_PCT", "FG2_PCT"]:
        with pytest.raises(ValueError):
            oznitelikleri_dogrula([*OZN, yasak], ["TS_PCT", "FG2_PCT"])
    assert not {"EFG_PCT", "PTS", "FGM", "FG3M"} & set(ayarlari_yukle()["verim"]["oznitelikler"])


def test_alarm_bayragi(tmp_path, caplog) -> None:
    """Gürültüsüz ilişkide doğrulama R2 > 0.90 olur: alarm true ve uyarı loglanır."""
    with caplog.at_level(logging.WARNING, logger="src.verim_model"):
        sonuc = verim_calistir(
            _ham_veri(gurultu=0.0), _ayar(["TS_PCT"]), rapor_dizini=tmp_path
        )
    m = sonuc["verim_metrikler"]["TS_PCT"]
    assert m["dogrulama"]["lightgbm"]["R2"] > 0.90
    assert m["alarm"] is True
    assert any("Sızıntı şüphesi" in r.getMessage() for r in caplog.records)


def test_verim_calistir_ciktilari(tmp_path, caplog) -> None:
    """Uçtan uca: JSON dosyaları şemaya uyar, NaN içermez, döndürülen içerikle aynıdır."""
    ham = _ham_veri(rastgele_hedef=True)
    ham.loc[ham.index[::11], "USG_PCT"] = np.nan
    ham.loc[ham.index[::13], "TS_PCT"] = np.nan
    ayar = _ayar(["TS_PCT", "FG2_PCT"])
    ayar["verim"]["karsi_oyuncu_sayisi"] = n_karsi = 6
    sonuc = verim_calistir(ham, ayar, rapor_dizini=tmp_path)
    metrik = json.loads((tmp_path / "verim_metrikler.json").read_text(encoding="utf-8"))
    karsi = json.loads((tmp_path / "karsi_olgusal.json").read_text(encoding="utf-8"))
    assert sonuc == {"verim_metrikler": metrik, "karsi_olgusal": karsi}
    assert "NaN" not in (tmp_path / "verim_metrikler.json").read_text(encoding="utf-8")
    assert "NaN" not in (tmp_path / "karsi_olgusal.json").read_text(encoding="utf-8")
    bayrak = json.loads((tmp_path / "test_kullanildi.flag").read_text(encoding="utf-8"))
    assert set(bayrak) == {"TS_PCT", "FG2_PCT"}
    for hedef in ["TS_PCT", "FG2_PCT"]:
        m = metrik[hedef]
        assert set(m) == {"dogrulama", "test", "parametreler", "shap", "kismi", "alarm"}
        for kume in ("dogrulama", "test"):
            assert set(m[kume]) == {"sezon_ortalamasi", "ridge", "lightgbm"}
            for model_metrik in m[kume].values():
                assert set(model_metrik) == {"MAE", "RMSE", "R2"}
        assert {"num_leaves", "learning_rate", "best_iteration", "ridge_alpha"} <= set(
            m["parametreler"]
        )
        assert m["alarm"] is False  # iki hedef de özniteliklerden bağımsız
        assert [a for a, _ in m["shap"]] and len(m["shap"]) == len(OZN)
        assert [d for d, _ in m["kismi"]] == pytest.approx(list(KISMI_IZGARA))
        satirlar = karsi[hedef]
        assert len(satirlar) == n_karsi + 1
        assert satirlar[-1]["PLAYER_NAME"] == "Ortalama oyuncu"
        assert satirlar[-1]["PLAYER_ID"] is None
        assert all(s["SEZON_YIL"] == 2025 for s in satirlar)
        assert set(satirlar[0]) == {
            "PLAYER_ID", "PLAYER_NAME", "SEZON_YIL", "PAR3", "PAR3_YENI", "TAHMIN", "TAHMIN_YENI",
            "FARK",
        }
    # 2025'te dakikası en yüksek n_karsi oyuncu (config: verim.karsi_oyuncu_sayisi)
    son = oyuncu_oznitelikleri(ham).query("SEZON_YIL == 2025").nlargest(n_karsi, "MIN")
    secilenler = [s["PLAYER_NAME"] for s in karsi["TS_PCT"][:n_karsi]]
    assert secilenler == son["PLAYER_NAME"].tolist()
    # aynı ayarlarla ikinci çalışma bayrak tarafından reddedilmez
    ikinci = verim_calistir(ham, ayar, rapor_dizini=tmp_path)
    assert ikinci == sonuc
    # oyuncu adıyla seçim: bulunamayan ad uyarıyla atlanır
    ad = son["PLAYER_NAME"].iloc[2]
    with caplog.at_level(logging.WARNING, logger="src.verim_model"):
        secimli = verim_calistir(
            ham, ayar, oyuncular=[ad, "Boyle Biri Yok"], rapor_dizini=tmp_path
        )
    adlar = [s["PLAYER_NAME"] for s in secimli["karsi_olgusal"]["TS_PCT"]]
    assert adlar == [ad, "Ortalama oyuncu"]
    assert any("Boyle Biri Yok" in r.getMessage() for r in caplog.records)
