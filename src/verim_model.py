"""Verim modeli: TS_PCT ve FG2_PCT için baseline'lar, LightGBM, test koruması, SHAP, karşı-olgusal.

Model ilişkiseldir, nedensel değildir: bir oyuncu-sezonun verimini şut profili ve bağlamla
açıklar. Değerlendirme zamana göre bölünmüş setlerle yapılır; test seti seçilen LightGBM
ayarlarıyla bir kez kullanılır ve bu, reports/test_kullanildi.flag dosyasıyla korunur.
"""

from __future__ import annotations

import json
import logging
import warnings
from pathlib import Path
from types import ModuleType
from typing import Any

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

from src.ayarlar import yol_al
from src.oyuncu import filtrele, oyuncu_oznitelikleri

LOG = logging.getLogger(__name__)

# Hedefi doğrudan içeren (isabetli şut / sayı tabanlı) sütunlar öznitelik olamaz.
YASAK_OZNITELIKLER: tuple[str, ...] = ("EFG_PCT", "PTS", "FGM", "FG3M", "FG_PCT")
KISMI_IZGARA: np.ndarray = np.round(np.arange(0, 0.80001, 0.05), 2)
KISMI_SUTUN = "PAR3"
ALARM_R2 = 0.90
KARSI_OYUNCU_SAYISI = 6
ORTALAMA_OYUNCU = "Ortalama oyuncu"
BAYRAK_ADI = "test_kullanildi.flag"
# Test bayrağında karşılaştırılan (ayarlanan) düğmeler; best_iteration bilgi amaçlıdır.
KARSILASTIRILAN_AYARLAR: tuple[str, ...] = ("num_leaves", "learning_rate")
JSON_ONDALIK = 6


def oznitelikleri_dogrula(oznitelikler: list[str], hedefler: list[str]) -> None:
    """Öznitelik listesinde hedeflerin kendisi veya hedefi doğrudan içeren sütun varsa
    ValueError fırlatır (sızıntı koruması)."""
    yasak = set(oznitelikler) & (set(YASAK_OZNITELIKLER) | set(hedefler))
    if yasak:
        raise ValueError(f"Hedef bilgisi içeren öznitelikler: {sorted(yasak)}")


def zamansal_bol(
    df: pd.DataFrame, bolme: dict[str, Any]
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Veriyi sezona göre (eğitim, doğrulama, test) kopyalarına böler.

    Eğitim: SEZON_YIL <= egitim_son_yil; doğrulama ve test: kapalı aralıklar.
    Aralıklar çakışıyor veya sıralı değilse ValueError fırlatır.
    """
    son = bolme["egitim_son_yil"]
    d0, d1 = bolme["dogrulama_yillari"]
    t0, t1 = bolme["test_yillari"]
    if not son < d0 <= d1 < t0 <= t1:
        raise ValueError(f"Bölme yılları ayrık ve sıralı değil: {bolme}")
    y = df["SEZON_YIL"]
    return df[y <= son].copy(), df[y.between(d0, d1)].copy(), df[y.between(t0, t1)].copy()


def model_verisi(
    df: pd.DataFrame, hedef: str, oznitelikler: list[str]
) -> tuple[pd.DataFrame, pd.Series]:
    """Hedefi NaN olan satırları atıp (X, y) döndürür; öznitelik NaN'ları korunur."""
    d = df[df[hedef].notna()]
    return d[oznitelikler].copy(), d[hedef].astype(float).copy()


def metrikler(y: pd.Series | np.ndarray, tahmin: np.ndarray) -> dict[str, float]:
    """MAE, RMSE ve R2 değerlerini döndürür."""
    return {
        "MAE": float(mean_absolute_error(y, tahmin)),
        "RMSE": float(root_mean_squared_error(y, tahmin)),
        "R2": float(r2_score(y, tahmin)),
    }


def _ridge_hatti(alpha: float, random_state: int) -> Pipeline:
    """Medyan doldurma + StandardScaler + Ridge hattı."""
    return make_pipeline(
        SimpleImputer(strategy="median"),
        StandardScaler(),
        Ridge(alpha=alpha, random_state=random_state),
    )


def ridge_ayarla(
    egitim: pd.DataFrame,
    dogrulama: pd.DataFrame,
    hedef: str,
    oznitelikler: list[str],
    alphalar: list[float],
    random_state: int,
) -> tuple[Pipeline, float]:
    """Her alpha için hattı eğitimde fit eder, doğrulama MAE'si en düşük olanı döndürür.

    Tek alpha verilirse seçim yapılmaz ve doğrulama hedefi hiç okunmaz.
    Döner: (fit edilmiş hat, seçilen alpha).
    """
    Xe, ye = model_verisi(egitim, hedef, oznitelikler)
    if len(alphalar) == 1:
        return _ridge_hatti(float(alphalar[0]), random_state).fit(Xe, ye), float(alphalar[0])
    Xd, yd = model_verisi(dogrulama, hedef, oznitelikler)
    en_iyi: tuple[Pipeline, float] | None = None
    en_iyi_mae = np.inf
    for alpha in alphalar:
        hat = _ridge_hatti(float(alpha), random_state).fit(Xe, ye)
        mae = mean_absolute_error(yd, hat.predict(Xd))
        if mae < en_iyi_mae:
            en_iyi, en_iyi_mae = (hat, float(alpha)), mae
    if en_iyi is None:
        raise ValueError("Ridge alpha listesi boş.")
    return en_iyi


def baseline_tahminleri(
    egitim: pd.DataFrame,
    degerlendirme: pd.DataFrame,
    hedef: str,
    oznitelikler: list[str],
    alphalar: list[float],
    random_state: int,
) -> dict[str, np.ndarray]:
    """Değerlendirme setinin hedefi dolu satırları için baseline tahminleri döndürür.

    "sezon_ortalamasi": eğitim setinin genel hedef ortalaması (değerlendirme sezonuna ait
    hiçbir bilgi kullanılmaz; ad arayüz için korunmuştur). "ridge": eğitimde fit edilen
    medyan doldurma + StandardScaler + Ridge. Birden çok alpha verilirse alpha bu
    değerlendirme setinde seçilir, bu yüzden değerlendirme doğrulama seti olmalıdır;
    test için doğrulamada seçilen alpha tek elemanlı liste olarak verilir.
    Dizi sırası model_verisi(degerlendirme, ...) satırlarıyla aynıdır.
    """
    _, ye = model_verisi(egitim, hedef, oznitelikler)
    Xd, _ = model_verisi(degerlendirme, hedef, oznitelikler)
    hat, _ = ridge_ayarla(egitim, degerlendirme, hedef, oznitelikler, alphalar, random_state)
    return {
        "sezon_ortalamasi": np.full(len(Xd), float(ye.mean())),
        "ridge": hat.predict(Xd),
    }


def lgbm_ayarla(
    egitim: pd.DataFrame,
    dogrulama: pd.DataFrame,
    hedef: str,
    oznitelikler: list[str],
    izgara: dict[str, Any],
    random_state: int,
) -> tuple[lgb.LGBMRegressor, dict[str, Any]]:
    """num_leaves × learning_rate ızgarasını erken durdurmayla dener, doğrulama MAE'si en
    düşük modeli seçer.

    Erken durdurma doğrulama setinde L1 (MAE) metriğiyle yapılır. Eşitlikte ızgaradaki ilk
    ayar kazanır. Döner: (model, {"num_leaves", "learning_rate", "best_iteration",
    "dog_mae"}).
    """
    Xe, ye = model_verisi(egitim, hedef, oznitelikler)
    Xd, yd = model_verisi(dogrulama, hedef, oznitelikler)
    en_iyi: tuple[lgb.LGBMRegressor, dict[str, Any]] | None = None
    for num_leaves in izgara["num_leaves"]:
        for learning_rate in izgara["learning_rate"]:
            model = lgb.LGBMRegressor(
                num_leaves=int(num_leaves),
                learning_rate=float(learning_rate),
                n_estimators=int(izgara["n_estimators"]),
                metric="l1",
                random_state=random_state,
                verbose=-1,
            )
            model.fit(
                Xe,
                ye,
                eval_X=Xd,
                eval_y=yd,
                callbacks=[lgb.early_stopping(int(izgara["early_stopping"]), verbose=False)],
            )
            mae = float(mean_absolute_error(yd, model.predict(Xd)))
            LOG.debug("LightGBM %s nl=%s lr=%s -> MAE %.5f", hedef, num_leaves, learning_rate, mae)
            if en_iyi is None or mae < en_iyi[1]["dog_mae"]:
                en_iyi = (
                    model,
                    {
                        "num_leaves": int(num_leaves),
                        "learning_rate": float(learning_rate),
                        "best_iteration": int(model.best_iteration_),
                        "dog_mae": mae,
                    },
                )
    if en_iyi is None:
        raise ValueError("LightGBM ızgarası boş.")
    return en_iyi


def test_bayragi_yolu() -> Path:
    """Test seti koruma bayrağının yolu: reports/test_kullanildi.flag."""
    return yol_al("raporlar") / BAYRAK_ADI


def _bayrak_oku(bayrak_yolu: Path) -> dict[str, Any]:
    """Bayrak dosyasını okur; biçim tanınmıyorsa RuntimeError fırlatır."""
    try:
        kayit = json.loads(bayrak_yolu.read_text(encoding="utf-8"))
    except json.JSONDecodeError as hata:
        raise RuntimeError(f"Test bayrağı okunamadı (JSON değil): {bayrak_yolu}") from hata
    if not isinstance(kayit, dict):
        raise RuntimeError(f"Test bayrağı {{hedef: parametreler}} biçiminde değil: {kayit}")
    return kayit


def test_degerlendir(
    model: lgb.LGBMRegressor,
    parametreler: dict[str, Any],
    test: pd.DataFrame,
    hedef: str,
    oznitelikler: list[str],
    bayrak_yolu: Path,
) -> dict[str, float]:
    """Seçilen modeli test setinde değerlendirir; test setinin tek ayarla kullanımını korur.

    Bayrak {hedef: parametreler} JSON'udur (dog_mae hariç). Bayrak yoksa yazılır; hedef
    bayrakta yoksa eklenir. Karşılaştırma yalnızca ayarlanan düğmeler (num_leaves,
    learning_rate) üzerinden yapılır: bunlar kayıtlıdan farklıysa RuntimeError fırlatılır,
    aynıysa metrikler yeniden hesaplanır. best_iteration bilgi amaçlı yazılır ama
    karşılaştırılmaz; LightGBM'in erken durdurması başka bir makinede birkaç tur farklı
    durabilir ve bu, test setinin farklı bir ayarla kullanılması anlamına gelmez
    (bkz. KARARLAR.md).
    """
    bayrak_yolu = Path(bayrak_yolu)
    yeni = json.loads(
        json.dumps(_json_uyumlu({k: v for k, v in parametreler.items() if k != "dog_mae"}))
    )
    kayit = _bayrak_oku(bayrak_yolu) if bayrak_yolu.exists() else {}
    if hedef in kayit:
        kayitli = kayit[hedef]
        if not isinstance(kayitli, dict) or any(
            kayitli.get(anahtar) != yeni.get(anahtar) for anahtar in KARSILASTIRILAN_AYARLAR
        ):
            raise RuntimeError(
                f"Test seti {hedef} için farklı ayarlarla zaten kullanıldı: "
                f"kayıtlı {kayit[hedef]}, yeni {yeni}"
            )
        LOG.info("Test bayrağı %s için aynı ayarlarla kayıtlı; yeniden hesaplanıyor.", hedef)
    else:
        kayit[hedef] = yeni
        bayrak_yolu.parent.mkdir(parents=True, exist_ok=True)
        bayrak_yolu.write_text(json.dumps(kayit, ensure_ascii=False, indent=2), encoding="utf-8")
        LOG.info("Test bayrağı yazıldı (%s): %s", hedef, bayrak_yolu)
    X, y = model_verisi(test, hedef, oznitelikler)
    return metrikler(y, model.predict(X))


def tum_veride_egit(
    df: pd.DataFrame,
    hedef: str,
    oznitelikler: list[str],
    parametreler: dict[str, Any],
    random_state: int,
) -> lgb.LGBMRegressor:
    """Seçilen ayarlarla, n_estimators = best_iteration olacak şekilde verilen tüm veride
    (2000-2025) LightGBM'i yeniden eğitir."""
    X, y = model_verisi(df, hedef, oznitelikler)
    model = lgb.LGBMRegressor(
        num_leaves=int(parametreler["num_leaves"]),
        learning_rate=float(parametreler["learning_rate"]),
        n_estimators=max(1, int(parametreler["best_iteration"])),
        random_state=random_state,
        verbose=-1,
    )
    return model.fit(X, y)


def _shap_yukle() -> ModuleType:
    """shap'i geç yükler (içe aktarımı yavaştır); içe aktarım sırasında shap'in
    matplotlib renk haritalarından tetiklediği PendingDeprecationWarning'i bastırır."""
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=PendingDeprecationWarning, module=r"shap\.")
        import shap
    return shap


def shap_onemleri(
    model: lgb.LGBMRegressor, X: pd.DataFrame, n: int = 2000, random_state: int = 42
) -> pd.DataFrame:
    """TreeExplainer ile ortalama mutlak SHAP değerlerini hesaplar.

    X n satırdan büyükse random_state ile n satırlık örneklem kullanılır.
    Döner: OZNITELIK, ORT_ABS_SHAP sütunları; ORT_ABS_SHAP azalan.
    """
    shap = _shap_yukle()
    ornek = X.sample(n=n, random_state=random_state) if len(X) > n else X
    degerler = np.asarray(shap.TreeExplainer(model).shap_values(ornek))
    sonuc = pd.DataFrame(
        {"OZNITELIK": list(X.columns), "ORT_ABS_SHAP": np.abs(degerler).mean(axis=0)}
    )
    return sonuc.sort_values("ORT_ABS_SHAP", ascending=False, kind="stable").reset_index(
        drop=True
    )


def kismi_bagimlilik(
    model: lgb.LGBMRegressor, X: pd.DataFrame, sutun: str, izgara: np.ndarray
) -> pd.DataFrame:
    """Kısmi bağımlılık: sütun her ızgara değerine sabitlenince X üzerindeki ortalama tahmin.

    Döner: DEGER, ORT_TAHMIN sütunları (ızgara sırasıyla).
    """
    ortalamalar = []
    for deger in izgara:
        Xk = X.copy()
        Xk[sutun] = float(deger)
        ortalamalar.append(float(np.mean(model.predict(Xk))))
    return pd.DataFrame({"DEGER": np.asarray(izgara, dtype=float), "ORT_TAHMIN": ortalamalar})


def karsi_olgusal(
    model: lgb.LGBMRegressor, satirlar: pd.DataFrame, oznitelikler: list[str], artis: float
) -> pd.DataFrame:
    """Her satır için PAR3 artis kadar (0-1 aralığına kırpılarak) artırılınca tahmin farkı.

    Döner: PLAYER_NAME, SEZON_YIL, PAR3, PAR3_YENI, TAHMIN, TAHMIN_YENI, FARK (satırlarda
    PLAYER_ID varsa ilk sütun olarak o da). Girdi değiştirilmez.
    """
    X = satirlar[oznitelikler].copy()
    tahmin = model.predict(X)
    X["PAR3"] = np.clip(X["PAR3"].to_numpy(dtype=float) + artis, 0.0, 1.0)
    tahmin_yeni = model.predict(X)
    kimlik = ({"PLAYER_ID": satirlar["PLAYER_ID"].to_numpy(dtype=float)}
              if "PLAYER_ID" in satirlar.columns else {})
    return pd.DataFrame(
        {
            **kimlik,
            "PLAYER_NAME": satirlar["PLAYER_NAME"].to_numpy(),
            "SEZON_YIL": satirlar["SEZON_YIL"].to_numpy(),
            "PAR3": satirlar["PAR3"].to_numpy(dtype=float),
            "PAR3_YENI": X["PAR3"].to_numpy(),
            "TAHMIN": tahmin,
            "TAHMIN_YENI": tahmin_yeni,
            "FARK": tahmin_yeni - tahmin,
        }
    )


def karsi_olgusal_satirlari(
    df: pd.DataFrame, oznitelikler: list[str], yil: int, oyuncular: list[str] | None = None,
    n: int = KARSI_OYUNCU_SAYISI,
) -> pd.DataFrame:
    """Karşı-olgusal için yil sezonundan satırları seçer ve sona "Ortalama oyuncu" ekler.

    oyuncular None ise dakikası en yüksek n oyuncu; verilirse PLAYER_NAME
    eşleşmeleri verilen sırayla (bulunamayan adlar uyarıyla atlanır). Ortalama oyuncu
    satırının öznitelikleri o sezonun medyanlarıdır.
    """
    son = df[df["SEZON_YIL"] == yil]
    if son.empty:
        LOG.warning("Karşı-olgusal: %d sezonunda satır yok.", yil)
    if oyuncular is None:
        secim = son.sort_values("MIN", ascending=False, kind="stable").head(n)
    else:
        parcalar = []
        for ad in oyuncular:
            eslesen = son[son["PLAYER_NAME"] == ad]
            if eslesen.empty:
                LOG.warning("Karşı-olgusal: %s %d sezonunda bulunamadı, atlandı.", ad, yil)
            parcalar.append(eslesen)
        secim = pd.concat([son.head(0), *parcalar])
    ortalama = son[oznitelikler].median().to_frame().T
    ortalama["PLAYER_NAME"] = ORTALAMA_OYUNCU
    ortalama["SEZON_YIL"] = yil
    kimlik = ["PLAYER_ID"] if "PLAYER_ID" in secim.columns else []
    sutunlar = [*kimlik, "PLAYER_NAME", *[s for s in oznitelikler if s != "SEZON_YIL"],
                "SEZON_YIL"]
    if kimlik:
        ortalama["PLAYER_ID"] = np.nan  # ortalama oyuncunun kimliği yok
    return pd.concat([secim[sutunlar], ortalama[sutunlar]], ignore_index=True)


def _json_uyumlu(nesne: Any) -> Any:
    """numpy türlerini Python türlerine çevirir, NaN/inf'i None yapar, ondalıkları yuvarlar."""
    if isinstance(nesne, dict):
        return {str(k): _json_uyumlu(v) for k, v in nesne.items()}
    if isinstance(nesne, (list, tuple, np.ndarray)):
        return [_json_uyumlu(v) for v in nesne]
    if isinstance(nesne, (bool, np.bool_)):
        return bool(nesne)
    if isinstance(nesne, (int, np.integer)):
        return int(nesne)
    if isinstance(nesne, (float, np.floating)):
        return round(float(nesne), JSON_ONDALIK) if np.isfinite(nesne) else None
    return nesne


def _json_yaz(icerik: Any, yol: Path) -> None:
    """İçeriği UTF-8 JSON olarak yazar (NaN yazılmaz)."""
    yol.write_text(
        json.dumps(icerik, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8"
    )
    LOG.info("Yazıldı: %s", yol)


def verim_calistir(
    df: pd.DataFrame,
    ayar: dict[str, Any],
    oyuncular: list[str] | None = None,
    rapor_dizini: Path | None = None,
) -> dict[str, Any]:
    """Ham ana tablodan her verim hedefi için modelleme zincirini çalıştırır.

    Sıra: öznitelikler + filtre → zamansal bölme → baseline'lar ve LightGBM doğrulama
    metrikleri → test bir kez (bayrakla korunur; üç model de test edilir, ayarlar
    doğrulamada seçilmiştir) → tüm veride yeniden eğitim → SHAP, PAR3 kısmi bağımlılığı,
    karşı-olgusal (veri.bitis_yil sezonu; oyuncular verilmezse dakikası en yüksek
    verim.karsi_oyuncu_sayisi oyuncu, her
    durumda + "Ortalama oyuncu"). Doğrulama R2 > 0.90 ise sızıntı şüphesi uyarısı loglanır
    ve "alarm" true olur. rapor_dizini/verim_metrikler.json ve karsi_olgusal.json yazılır;
    döner: {"verim_metrikler": ..., "karsi_olgusal": ...} (yazılan içerikle aynı).
    """
    v = ayar["verim"]
    rs = int(ayar["model"]["random_state"])
    ozn = list(v["oznitelikler"])
    oznitelikleri_dogrula(ozn, list(v["hedefler"]))
    rapor_dizini = Path(rapor_dizini) if rapor_dizini is not None else yol_al("raporlar", ayar)
    rapor_dizini.mkdir(parents=True, exist_ok=True)
    bayrak = rapor_dizini / BAYRAK_ADI

    d = filtrele(oyuncu_oznitelikleri(df), ayar["filtre"]["min_gp"], ayar["filtre"]["min_dakika"])
    egitim, dogrulama, test = zamansal_bol(d, ayar["bolme"])
    karsi_satir = karsi_olgusal_satirlari(d, ozn, int(ayar["veri"]["bitis_yil"]), oyuncular,
                                          int(v.get("karsi_oyuncu_sayisi", KARSI_OYUNCU_SAYISI)))
    LOG.info(
        "Verim verisi: eğitim %d, doğrulama %d, test %d satır",
        len(egitim), len(dogrulama), len(test),
    )

    metrik_sonuc: dict[str, Any] = {}
    karsi_sonuc: dict[str, Any] = {}
    for hedef in v["hedefler"]:
        _, alpha = ridge_ayarla(egitim, dogrulama, hedef, ozn, v["ridge_alpha"], rs)
        lgbm, param = lgbm_ayarla(egitim, dogrulama, hedef, ozn, v["lgbm"], rs)
        Xd, yd = model_verisi(dogrulama, hedef, ozn)
        dog = {
            ad: metrikler(yd, t)
            for ad, t in baseline_tahminleri(egitim, dogrulama, hedef, ozn, [alpha], rs).items()
        }
        dog["lightgbm"] = metrikler(yd, lgbm.predict(Xd))
        alarm = dog["lightgbm"]["R2"] > ALARM_R2
        if alarm:
            LOG.warning(
                "Sızıntı şüphesi: %s için LightGBM doğrulama R2 = %.3f > %.2f",
                hedef, dog["lightgbm"]["R2"], ALARM_R2,
            )

        # Test seti: önce bayrak kontrolü (farklı ayarda burada durur), sonra baseline'lar.
        tst = {"lightgbm": test_degerlendir(lgbm, param, test, hedef, ozn, bayrak)}
        _, yt = model_verisi(test, hedef, ozn)
        for ad, t in baseline_tahminleri(egitim, test, hedef, ozn, [alpha], rs).items():
            tst[ad] = metrikler(yt, t)
        tst = {ad: tst[ad] for ad in ("sezon_ortalamasi", "ridge", "lightgbm")}

        tam = tum_veride_egit(d, hedef, ozn, param, rs)
        Xtam, _ = model_verisi(d, hedef, ozn)
        shap_df = shap_onemleri(tam, Xtam, random_state=rs)
        kismi_df = kismi_bagimlilik(tam, Xtam, KISMI_SUTUN, KISMI_IZGARA)
        karsi_df = karsi_olgusal(tam, karsi_satir, ozn, float(v["karsi_olgusal_artis"]))
        LOG.info(
            "%s: doğrulama %s, test %s, ayarlar %s", hedef, dog["lightgbm"], tst["lightgbm"], param
        )

        metrik_sonuc[hedef] = {
            "dogrulama": dog,
            "test": tst,
            "parametreler": {
                **{k: val for k, val in param.items() if k != "dog_mae"},
                "ridge_alpha": alpha,
            },
            "shap": shap_df[["OZNITELIK", "ORT_ABS_SHAP"]].to_numpy().tolist(),
            "kismi": kismi_df[["DEGER", "ORT_TAHMIN"]].to_numpy().tolist(),
            "alarm": bool(alarm),
        }
        karsi_sonuc[hedef] = karsi_df.to_dict(orient="records")

    metrik_json = _json_uyumlu(metrik_sonuc)
    karsi_json = _json_uyumlu(karsi_sonuc)
    _json_yaz(metrik_json, rapor_dizini / "verim_metrikler.json")
    _json_yaz(karsi_json, rapor_dizini / "karsi_olgusal.json")
    return {"verim_metrikler": metrik_json, "karsi_olgusal": karsi_json}
