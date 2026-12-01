"""Üçlük devrimini anlatan tek sayfalık analiz sitesini üretir (`site/ucluk-devrimi.html`, K-049).

`site/sablon.html` içindeki yer tutucular, notebook'un `reports/` altına yazdığı çıktılar ve
`config.yaml` ile doldurulur. Sayfadaki her sayı bu dosyalardan gelir; elle yazılmış sayı
yoktur. Sayfa metni bazı bulgulara dayanır (ör. "LightGBM doğrulamada Ridge'i yener");
`anlati_kontrol` bu varsayımlardan biri verilerde artık doğru değilse siteyi üretmez.
Ağ erişimi gerekmez; Vercel `site/` klasörünü olduğu gibi sunar.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

import pandas as pd

from src.ayarlar import KOK_DIZIN, ayarlari_yukle, loglama_kur, yol_al
from src.saha import BOLGE_ADLARI, BOLGE_DEGERI, BOLGELER
from src.verim_model import ORTALAMA_OYUNCU

LOG = logging.getLogger(__name__)

SITE_DIZIN = KOK_DIZIN / "site"
LIG_SERILERI = ["PAR3", "FG3A_100", "TS_PCT", "PTS_100", "SUT_BASI_2", "SUT_BASI_3",
                "FG3_PCT", "FG2_PCT", "TEMPO", "UCLUK_SAYI_PAYI"]
MODEL_ADLARI = {"sezon_ortalamasi": "Eğitim ortalaması", "ridge": "Ridge",
                "lightgbm": "LightGBM"}
YER_TUTUCU_DESENI = re.compile(r"__[A-Z][A-Z0-9_]*__")
# Şablonda bulunması zorunlu yer tutucular. Şablon okunur okunmaz denetlenir; böylece
# eksik bir yer tutucu rapor dosyaları okunmadan yakalanır.
YER_TUTUCULAR: tuple[str, ...] = (
    "__PAR3_ILK__", "__PAR3_SON__", "__FG3A100_ILK__", "__FG3A100_SON__", "__ESIK_YIL__",
    "__SATIR__", "__N_FILTRELI__", "__K__", "__NOTEBOOK_URL__", "__VERI__",
    "__FANTEZI_URL__", "__ALT_UST_URL__",
    "__IKI_USTUN_YILLAR__", "__ILK_SEZON__", "__SON_SEZON__",
    "__SB2_ILK__", "__SB3_ILK__", "__SB2_SON__", "__SB3_SON__",
    "__TS_ILK__", "__TS_SON__", "__PTS100_ILK__", "__PTS100_SON__",
    "__HACIM_ESIK__", "__HACIM_ILK__", "__HACIM_SON__",
    "__SILUET__", "__ARTAN_TIP__", "__ARTAN_ILK__", "__ARTAN_SON__",
    "__AZALAN_TIP__", "__AZALAN_ILK__", "__AZALAN_SON__",
    "__TS_DOG_LGBM__", "__TS_DOG_RIDGE__", "__TS_DOG_ORT__", "__TS_TEST_LGBM__",
    "__TS_TEST_RIDGE__", "__KISMI_TS_ILK__", "__KISMI_TS_SON__", "__KISMI_FG2_ILK__",
    "__KISMI_FG2_SON__", "__KISMI_X_SON__", "__ARTIS__", "__KARSI_TS_MAKS__",
    "__MIN_GP__", "__MIN_DK__", "__FTA_KATSAYI__", "__K_MIN__", "__K_MAX__",
    "__EGITIM_SON__", "__DOG_ILK__", "__DOG_SON__", "__TEST_ILK__", "__TEST_SON__",
    "__SHAP_TS_PAY__", "__SHAP_FG2_PAY__", "__KARSI_N__",
    "__ORTA_ILK__", "__ORTA_SON__", "__UCLUK_BOLGE_ILK__", "__UCLUK_BOLGE_SON__",
    "__POTA_ILK__", "__POTA_SON__", "__SON_DONEM__", "__ORTA_SB_SON__", "__KOSE_SB_SON__",
    "__ORTA_IKILIK_ILK__", "__ORTA_IKILIK_SON__",
    "__HARITA_N__", "__HARITA_IKI_DONEMLI__", "__HARITA_ORTA_AZALAN__", "__ORNEK_SUT__",
    "__MIN_DONEM_SUT__",
    # K-040 – K-044: resmi lig toplamları, tarihçe, doğal deney, mesafe, tüm oyuncular.
    "__TEMPO_ILK__", "__TEMPO_SON__", "__USP_ILK__", "__USP_SON__", "__HUCUM_FARK_MIN__",
    "__HUCUM_FARK_MAKS__", "__SUT_FARK__", "__TOV_FARK__", "__PTS100_FARK__",
    "__TARIHCE_ILK__", "__FGA_ILK_SEZON__", "__SB3_FGA_ILK__", "__SB2_FGA_ILK__",
    "__TARIHCE_USTUN_YIL__", "__TIP_ERKEN_ILK__", "__TIP_ERKEN_SON__",
    "__ONCE_SEZON__", "__KISA_ILK_SEZON__", "__KISA_SON_SEZON__", "__DONUS_SEZON__",
    "__DD_PAR3_ONCE__", "__DD_PAR3_KISA__", "__DD_PAR3_KISA_SON__", "__DD_PAR3_SONRA__",
    "__DD_FG3_ONCE__", "__DD_FG3_KISA__", "__DD_SB3_ONCE__", "__DD_SB3_KISA__",
    "__DD_KIS_ARTAN__", "__DD_KIS_N__", "__DD_UZ_AZALAN__", "__DD_UZ_N__",
    "__DD_DEGISIM_N__", "__DD_DEGISIM_ILK__", "__DD_PLASEBO__", "__DD_PLASEBO_MIN__",
    "__DD_PLASEBO_MAKS__", "__DD_PLASEBO_N__", "__DD_PAY_KIS__", "__DD_PAY_UZ__",
    "__BK_SEZON__", "__BK_BOLGE__", "__BK_PAR3__",
    "__FG2_AYR_ILK__", "__FG2_AYR_SON__", "__AYR_FARK__", "__AYR_BILESIM__", "__AYR_ISABET__",
    "__AYR_BILESIM_PAY__", "__AYR_ISABET_PAY__", "__POTA_P_ILK__", "__POTA_P_SON__",
    "__BOYALI_P_ILK__", "__BOYALI_P_SON__", "__MESAFE_KAYIP__", "__MESAFE_KAYIP_ILK__",
    "__MESAFE_KAYIP_SON__", "__MESAFE_KAZANC__", "__MESAFE_KAZANC_ILK__",
    "__MESAFE_KAZANC_SON__", "__ORTA_ESIK__", "__ORTA_OY_ILK__", "__ORTA_OY_SON__",
    "__UCLUK_OY_ILK__", "__UCLUK_OY_SON__", "__KESISIM_SEZON__", "__ORTA_MEDYAN_ILK__",
    "__ORTA_MEDYAN_SON__", "__OB_SATIR__", "__TIP_ORTA_CUMLE__",
    "__SAHA_ILK_SEZON__", "__KARSI_SATIR__", "__KARSI_FG2_AZALAN__",
)
# "Neredeyse oybirliğiyle" denebilmesi için tepki veren takımların en az payı.
OYBIRLIGI_ESIK = 0.9
# Bölge verisinin kısa çizgiyi "tanımadığını" söyleyebilmek için gereken en az fark (oran).
BOLGE_KONTROL_ESIK = 0.05
# "Pota altının payı neredeyse yerinde kaldı" cümlesi için izin verilen mutlak pay değişimi.
POTA_SABIT_ESIK = 0.03
# Testte Ridge ile LightGBM "kabaca berabere" sayılırken izin verilen göreli MAE farkı.
BERABERE_ESIK = 0.05


def site_yolu() -> Path:
    """Üretilen analiz sayfasının yolunu döndürür (`site.analiz_sayfa`; kök ana sayfa ayrıdır)."""
    return SITE_DIZIN / str(ayarlari_yukle()["site"]["analiz_sayfa"])


def _virgul(x: float, basamak: int) -> str:
    """Sayıyı Türkçe ondalık virgülle yazar."""
    return f"{x:.{basamak}f}".replace(".", ",")


def _binlik(n: int) -> str:
    """Tam sayıyı Türkçe binlik ayırıcıyla (nokta) yazar."""
    return f"{n:,}".replace(",", ".")


def _yuzde(oran: float, basamak: int = 1) -> str:
    """0-1 arası oranı Türkçe yüzde biçiminde yazar (0,387 → '%38,7')."""
    return "%" + _virgul(oran * 100, basamak)


def _puan(oran: float, basamak: int = 2) -> str:
    """0-1 arası bir oran farkını yüzde puanı olarak yazar (0,0353 → '3,53')."""
    return _virgul(oran * 100, basamak)


def _sezon(yil: int) -> str:
    """Sezon başlangıç yılını '2000-01' biçiminde yazar."""
    return f"{yil}-{(yil + 1) % 100:02d}"


def _sezon_listesi(yillar: list[int]) -> str:
    """Sezon yıllarını Türkçe liste olarak yazar ('2021-22, 2022-23 ve 2024-25')."""
    adlar = [_sezon(int(y)) for y in yillar]
    if len(adlar) <= 1:
        return "".join(adlar)
    return ", ".join(adlar[:-1]) + " ve " + adlar[-1]


def _yuvarla(seri: pd.Series, basamak: int = 4) -> list[float]:
    """Seriyi JSON'a uygun, yuvarlanmış float listesine çevirir."""
    return [round(float(x), basamak) for x in seri]


def site_verisi(
    lig: pd.DataFrame,
    hacim: pd.DataFrame,
    liderler: pd.DataFrame,
    tipler: dict[str, Any],
    metrik: dict[str, Any],
    karsi: dict[str, Any],
) -> dict[str, Any]:
    """Sayfadaki betiğin grafik ve tablolar için kullandığı JSON verisini hazırlar.

    Girdiler Görev 6'nın rapor şemalarındadır (lig_sezon.csv, hacim.csv, donem_liderleri.csv,
    tipler.json, verim_metrikler.json, karsi_olgusal.json). Girdiler değiştirilmez.
    """
    lig = lig.sort_values("SEZON_YIL")
    lig_veri: dict[str, Any] = {"yillar": [int(y) for y in lig["SEZON_YIL"]]}
    for seri in LIG_SERILERI:
        lig_veri[seri] = _yuvarla(lig[seri])

    hacim = hacim.sort_values("SEZON_YIL")
    esik_sutunlari = [s for s in hacim.columns if s.startswith("ESIK_")]
    hacim_veri = {
        "yillar": [int(y) for y in hacim["SEZON_YIL"]],
        "seriler": [{"esik": s.removeprefix("ESIK_"), "degerler": [int(x) for x in hacim[s]]}
                    for s in esik_sutunlari],
    }

    lider_veri = [
        {"donem": r.DONEM, "sira": int(r.SIRA), "oyuncu": r.PLAYER_NAME,
         "fg3a": round(float(r.FG3A), 2), "fg3_pct": round(float(r.FG3_PCT), 4),
         **({"id": int(r.PLAYER_ID)} if "PLAYER_ID" in liderler.columns else {})}
        for r in liderler.sort_values(["DONEM", "SIRA"]).itertuples()
    ]

    # Yığılmış alanda iç katmandan dışa doğru: üçlük payı düşük tipten yükseğe.
    profil = sorted(tipler["profil"], key=lambda p: p["PAR3"])
    seriler = tipler["paylar"]["seriler"]
    tip_veri = {
        "k": int(tipler["k"]),
        "yillar": [int(y) for y in tipler["paylar"]["yillar"]],
        "seriler": [{"ad": p["TIP_ADI"], "pay": [round(float(x), 4) for x in seriler[p["TIP_ADI"]]]}
                    for p in profil],
        "profil": [{"ad": p["TIP_ADI"], "par3": round(float(p["PAR3"]), 4),
                    "ftr": round(float(p["FTR"]), 4), "ast": round(float(p["AST_PCT"]), 4),
                    "reb": round(float(p["REB_PCT"]), 4), "blk36": round(float(p["BLK_36"]), 2),
                    "usg": round(float(p["USG_PCT"]), 4), "n": int(p["N"]),
                    "ornek": p["ORNEK_OYUNCULAR"]} for p in profil],
    }

    modeller: dict[str, list[dict[str, Any]]] = {}
    shap: dict[str, list[list[Any]]] = {}
    kismi: dict[str, list[list[float]]] = {}
    for hedef, m in metrik.items():
        modeller[hedef] = [
            {"anahtar": anahtar, "ad": ad, "dog": m["dogrulama"].get(anahtar),
             "test": m["test"].get(anahtar)}
            for anahtar, ad in MODEL_ADLARI.items() if anahtar in m["dogrulama"]
        ]
        shap[hedef] = [[str(ad), round(float(d), 6)] for ad, d in m["shap"]]
        kismi[hedef] = [[round(float(x), 4), round(float(y), 6)] for x, y in m["kismi"]]

    # Karşı-olgusal: aynı oyuncu-sezonun her hedefteki sonucu tek satırda.
    satirlar: dict[tuple[str, int], dict[str, Any]] = {}
    for hedef, kayitlar in karsi.items():
        for r in kayitlar:
            anahtar = (r["PLAYER_NAME"], int(r["SEZON_YIL"]))
            satir = satirlar.setdefault(anahtar, {
                "oyuncu": r["PLAYER_NAME"], "sezon": int(r["SEZON_YIL"]),
                **({"id": int(r["PLAYER_ID"])} if r.get("PLAYER_ID") is not None else {}),
                "par3": round(float(r["PAR3"]), 4), "par3_yeni": round(float(r["PAR3_YENI"]), 4),
                "hedef": {},
            })
            satir["hedef"][hedef] = [round(float(r["TAHMIN"]), 6),
                                     round(float(r["TAHMIN_YENI"]), 6),
                                     round(float(r["FARK"]), 6)]

    return {"lig": lig_veri, "hacim": hacim_veri, "liderler": lider_veri, "tipler": tip_veri,
            "modeller": modeller, "shap": shap, "kismi": kismi,
            "karsi": list(satirlar.values())}


def saha_verisi(bolge_sezon: pd.DataFrame, bolge_donem: pd.DataFrame,
                esikler: dict[str, list[float]]) -> dict[str, Any]:
    """Şut haritası için sayfa verisini hazırlar (bolge_sezon.csv, bolge_donem.csv şeması).

    Her sezon ve dönem için bölge başına [pay, isabet, şut başına sayı] üçlüsü; bölgeler
    `BOLGELER` sırasındadır. Renk eşikleri config.yaml → saha.renk_esikleri'nden gelir.
    """
    def ucluler(t: pd.DataFrame) -> list[list[float]]:
        t = t.set_index("BOLGE").loc[BOLGELER]
        return [[round(float(r.FGA_PAYI), 4), round(float(r.FG_PCT), 4),
                 round(float(r.SUT_BASI), 4)] for r in t.itertuples()]

    yillar = sorted(int(y) for y in bolge_sezon["SEZON_YIL"].unique())
    donemler = list(dict.fromkeys(bolge_donem["DONEM"]))
    return {
        "bolgeler": [{"kod": b, "ad": BOLGE_ADLARI[b], "deger": BOLGE_DEGERI[b]}
                     for b in BOLGELER],
        "yillar": yillar,
        "sezonlar": [ucluler(bolge_sezon[bolge_sezon["SEZON_YIL"] == y]) for y in yillar],
        "donemler": [{"etiket": d, "deger": ucluler(bolge_donem[bolge_donem["DONEM"] == d])}
                     for d in donemler],
        "esikler": {k: [float(x) for x in v] for k, v in esikler.items()},
    }


def _uclu(r: Any) -> list[float | None]:
    """Bir bölge satırını [pay, isabet, şut başına sayı] listesine çevirir (NaN → None)."""
    return [None if pd.isna(v) else round(float(v), 4) for v in (r.FGA_PAYI, r.FG_PCT, r.SUT_BASI)]


def _lig_paylari(bolge_sezon: pd.DataFrame, bas: int, bit: int) -> list[list[float | None]]:
    """Lig geneli bölge değerlerini `bas`..`bit` sezonlarının toplamlarından hesaplar."""
    d = bolge_sezon[bolge_sezon["SEZON_YIL"].between(bas, bit)]
    t = d.groupby("BOLGE")[["FGM", "FGA"]].sum().loc[BOLGELER]
    t["FGA_PAYI"] = t["FGA"] / t["FGA"].sum()
    t["FG_PCT"] = t["FGM"] / t["FGA"]
    t["SUT_BASI"] = t["FG_PCT"] * pd.Series(BOLGE_DEGERI)
    return [_uclu(r) for r in t.itertuples()]


def _donem_araligi(etiket: str) -> tuple[int, int]:
    """'2005-2009' → (2005, 2009); '2025' → (2025, 2025)."""
    parca = [int(x) for x in etiket.split("-")]
    return parca[0], parca[-1]


def oyuncu_haritasi_verisi(secilen: pd.DataFrame, oyuncu_bolge: pd.DataFrame,
                           ornek: pd.DataFrame, bolge_sezon: pd.DataFrame) -> list[dict[str, Any]]:
    """Oyuncu şut haritası için sayfa verisi (harita_oyunculari.csv, oyuncu_bolge.csv,
    oyuncu_sut_ornek.csv ve bolge_sezon.csv şemaları).

    Her oyuncu için dönemler (son öğe "Tümü"): şut sayısı, bölge başına [pay, isabet,
    şut başına sayı], aynı yılların lig geneli değerleri ve örnek noktalar
    ([x × 10, y × 10, isabet] düz liste; "Tümü" tüm şutlardan ayrı örneklenir).
    """
    sonuc = []
    for r in secilen.itertuples():
        ob = oyuncu_bolge[oyuncu_bolge["PLAYER_ID"] == r.PLAYER_ID]
        etiketler = [d for d in dict.fromkeys(ob["DONEM"]) if d != "Tümü"]
        etiketler = sorted(etiketler, key=lambda e: _donem_araligi(e)[0]) + ["Tümü"]
        donemler = []
        for etiket in etiketler:
            t = ob[ob["DONEM"] == etiket].set_index("BOLGE").loc[BOLGELER]
            bas, bit = ((int(r.ILK_YIL), int(r.SON_YIL)) if etiket == "Tümü"
                        else _donem_araligi(etiket))
            o = ornek[(ornek["PLAYER_ID"] == r.PLAYER_ID) & (ornek["DONEM"] == etiket)]
            noktalar = [int(v) for x, y, m in zip(o["X"], o["Y"], o["SHOT_MADE_FLAG"], strict=True)
                        for v in (round(x * 10), round(y * 10), int(m))]
            donemler.append({
                "etiket": etiket, "n": int(t["FGA"].sum()),
                "bolge": [_uclu(x) for x in t.itertuples()],
                "lig": _lig_paylari(bolge_sezon, bas, bit), "noktalar": noktalar,
            })
        sonuc.append({"id": int(r.PLAYER_ID), "ad": str(r.PLAYER_NAME),
                      "fg3a": int(round(float(r.FG3A_TOPLAM))),
                      "ilk": int(r.ILK_YIL), "son": int(r.SON_YIL), "donemler": donemler})
    return sonuc


def oyuncu_noktalarini_ayir(
    oyuncular: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[int, dict[str, list[int]]]]:
    """Oyuncu haritası verisinden noktaları ayırır (sayfa yalnızca özet taşır, noktalar ayrı dosya).

    Döner: noktaları çıkarılmış oyuncu listesi (yeni sözlükler) ve {oyuncu_id: {dönem: noktalar}}.
    """
    ozet, noktalar = [], {}
    for o in oyuncular:
        noktalar[o["id"]] = {d["etiket"]: d["noktalar"] for d in o["donemler"]}
        ozet.append(dict(o, donemler=[{k: v for k, v in d.items() if k != "noktalar"}
                                      for d in o["donemler"]]))
    return ozet, noktalar


def saha_anlati_kontrol(saha: dict[str, Any], bulgular: dict[str, Any]) -> list[str]:
    """Şut haritası bölümünün sabit cümlelerini verilere karşı denetler; ihlalleri döndürür.

    Cümleler: orta mesafe en çok pay kaybeden bölge; üçlük bölgelerinin payı arttı; pota
    altının payı neredeyse yerinde kaldı; son dönemde orta mesafe şut başına en az sayı
    getiren bölge; ikiliklerin içinde orta mesafenin payı düştü.
    """
    ihlaller: list[str] = []
    ilk, son = bulgular["bolge_pay_ilk"], bulgular["bolge_pay_son"]
    fark = {b: son[b] - ilk[b] for b in BOLGELER}
    if min(fark, key=fark.get) != "ORTA":
        ihlaller.append("en çok pay kaybeden bölge orta mesafe değil")
    if not (son["KOSE3"] > ilk["KOSE3"] and son["KAVIS3"] > ilk["KAVIS3"]):
        ihlaller.append("üçlük bölgelerinin payı artmadı")
    if abs(fark["POTA_ALTI"]) >= POTA_SABIT_ESIK:
        ihlaller.append("pota altının payı 'neredeyse yerinde' değil")
    sb = [u[2] for u in saha["donemler"][-1]["deger"]]
    if BOLGELER[sb.index(min(sb))] != "ORTA":
        ihlaller.append("son dönemde şut başına en az getiren bölge orta mesafe değil")
    if not bulgular["orta_ikilik_son"] < bulgular["orta_ikilik_ilk"]:
        ihlaller.append("ikiliklerin içinde orta mesafenin payı düşmedi")
    if "harita_orta_azalan" in bulgular and not (
            bulgular["harita_orta_azalan"] * 2 > bulgular["harita_iki_donemli"]):
        ihlaller.append("oyuncu haritaları: orta mesafe payı oyuncuların çoğunda düşmedi")
    return ihlaller


def _saha_degerleri(saha: dict[str, Any], bulgular: dict[str, Any]) -> dict[str, str]:
    """Şut haritası bölümünün metin yer tutucularını hesaplar."""
    ilk, son = bulgular["bolge_pay_ilk"], bulgular["bolge_pay_son"]
    son_donem = saha["donemler"][-1]
    sb = dict(zip(BOLGELER, (u[2] for u in son_donem["deger"]), strict=True))
    return {
        "__ORTA_ILK__": _yuzde(ilk["ORTA"]),
        "__ORTA_SON__": _yuzde(son["ORTA"]),
        "__UCLUK_BOLGE_ILK__": _yuzde(ilk["KOSE3"] + ilk["KAVIS3"]),
        "__UCLUK_BOLGE_SON__": _yuzde(son["KOSE3"] + son["KAVIS3"]),
        "__POTA_ILK__": _yuzde(ilk["POTA_ALTI"]),
        "__POTA_SON__": _yuzde(son["POTA_ALTI"]),
        "__SON_DONEM__": str(son_donem["etiket"]),
        "__ORTA_SB_SON__": _virgul(sb["ORTA"], 2),
        "__KOSE_SB_SON__": _virgul(sb["KOSE3"], 2),
        "__ORTA_IKILIK_ILK__": _yuzde(bulgular["orta_ikilik_ilk"]),
        "__ORTA_IKILIK_SON__": _yuzde(bulgular["orta_ikilik_son"]),
        "__HARITA_N__": str(int(bulgular["harita_oyuncu_sayisi"])),
        "__HARITA_IKI_DONEMLI__": str(int(bulgular["harita_iki_donemli"])),
        "__HARITA_ORTA_AZALAN__": str(int(bulgular["harita_orta_azalan"])),
    }


# --- Resmi lig toplamları, tarihçe, doğal deney, mesafe, tüm oyuncular (K-040 – K-044) --------

def _opsiyonel(seri: pd.Series, basamak: int = 4) -> list[float | None]:
    """Seriyi JSON listesine çevirir; NaN değerler None (JSON null) olur."""
    return [None if pd.isna(x) else round(float(x), basamak) for x in seri]


def tarihce_verisi(tarihce: pd.DataFrame) -> dict[str, Any]:
    """1979-80'den başlayan lig tarihçesi grafiği için veri (lig_tarihce.csv şeması).

    Sayıların üçlükten gelen payı tüm sezonlarda vardır; şut denemesine dayanan seriler
    (PAR3, şut başına sayı, tempo) denemelerin kayıtlı olduğu ilk sezondan (`fga_ilk`) başlar.
    """
    t = tarihce.sort_values("SEZON_YIL")
    tam = t.dropna(subset=["FGA"])
    return {
        "yillar": [int(y) for y in t["SEZON_YIL"]],
        "USP": _yuvarla(t["UCLUK_SAYI_PAYI"]),
        "fga_ilk": int(tam["SEZON_YIL"].iloc[0]),
        **{s: _yuvarla(tam[s]) for s in ("PAR3", "SUT_BASI_2", "SUT_BASI_3", "TEMPO", "FG3A_100",
                                         "TS_PCT", "PTS_100")},
    }


def deney_verisi(deney: dict[str, Any], artis: pd.DataFrame, takim_pencere: pd.DataFrame,
                 lig_pencere: pd.DataFrame) -> dict[str, Any]:
    """Doğal deney grafikleri için veri.

    `artis`: takim_artis_paylari.csv; `takim_pencere`: kısa çizgi çevresinde takım × sezon PAR3
    (TEAM_ID, SEZON_YIL, PAR3); `lig_pencere`: aynı sezonların lig PAR3'ü. Takım serilerinde
    o sezon ligde olmayan takımın değeri null'dır.
    """
    yillar = sorted(int(y) for y in lig_pencere["SEZON_YIL"])
    p = takim_pencere.pivot(index="TEAM_ID", columns="SEZON_YIL", values="PAR3").reindex(
        columns=yillar)
    return {
        "kisa": [int(deney["ilk"]), int(deney["son"])],
        "kural": [int(deney["ilk"]), int(deney["son"]) + 1],
        "artis": {"yillar": [int(y) for y in artis["SEZON_YIL"]], "pay": _yuvarla(artis["PAY"])},
        "plasebo": round(float(deney["plasebo_ortalama"]), 4),
        "pencere": {"yillar": yillar,
                    "lig": _yuvarla(lig_pencere.sort_values("SEZON_YIL")["PAR3"]),
                    "takimlar": [_opsiyonel(p.loc[t]) for t in p.index]},
    }


def mesafe_verisi(mesafe: pd.DataFrame) -> dict[str, Any]:
    """Mesafe dilimi grafiği için veri (mesafe_sezon.csv şeması): her sezon için dilim başına
    [pay, isabet]; dilimler `MESAFELER` sırasında."""
    from src.saha import MESAFE_ADLARI, MESAFELER

    yillar = sorted(int(y) for y in mesafe["SEZON_YIL"].unique())
    sezonlar = []
    for y in yillar:
        t = mesafe[mesafe["SEZON_YIL"] == y].set_index("MESAFE").reindex(MESAFELER)
        sezonlar.append([[round(float(r.FGA_PAYI), 4), round(float(r.FG_PCT), 4)]
                         for r in t.itertuples()])
    return {"dilimler": [{"kod": m, "ad": MESAFE_ADLARI[m]} for m in MESAFELER],
            "yillar": yillar, "sezonlar": sezonlar}


def orta_verisi(orta: pd.DataFrame) -> dict[str, Any]:
    """Orta mesafeci / üçlükçü sayısı grafiği için veri (orta_mesafe_oyuncu.csv şeması)."""
    o = orta.sort_values("SEZON_YIL")
    return {"yillar": [int(y) for y in o["SEZON_YIL"]],
            "orta": [int(x) for x in o["ORTA_OYUNCU"]],
            "ucluk": [int(x) for x in o["UCLUK_OYUNCU"]]}


def genisleme_anlati_kontrol(bulgular: dict[str, Any], deney: dict[str, Any],
                             ayr: dict[str, Any], tarihce: pd.DataFrame,
                             artis: pd.DataFrame) -> list[str]:
    """Yeni bölümlerin sabit cümlelerini verilere karşı denetler; ihlalleri döndürür.

    Cümleler: formül hücumu resmi hücumdan yüksek; oyuncu toplamında top kaybı eksik ve 100
    hücumda sayı fazlaydı; şut kaydının başladığı sezonda üçlük ikilikten az getiriyordu ve
    sonra bir sezon onu geçti; çizgi kısalınca üçlük payı arttı (en büyük yıllık artış), geri
    gelince düştü (en büyük yıllık düşüş); takımların neredeyse hepsi aynı yönde tepki verdi ve
    iki kural sezonu plasebo aralığının dışında; bölge verisi kısa çizgiyi tanımıyor; 2P%
    artışının çoğu bölge içi isabetten, pota altında ve boyalı alanda isabet arttı;
    orta mesafeciler azaldı ve üçlükçüler onları geçti.
    """
    ihlaller: list[str] = []
    b = bulgular
    if not b["hucum_fark_min"] > 0:
        ihlaller.append("formül hücumu her sezon resmi hücumdan yüksek değil")
    if not (b["tov_hep_eksik"] and b["pts100_fark_maks"] > 0):
        ihlaller.append("oyuncu toplamı: top kaybı eksik / 100 hücumda sayı fazla tutmuyor")
    t = tarihce.set_index("SEZON_YIL")
    fga_ilk = int(b["tarihce_fga_ilk_yil"])
    if not t.loc[fga_ilk, "SUT_BASI_3"] < t.loc[fga_ilk, "SUT_BASI_2"]:
        ihlaller.append("şut kaydının ilk sezonunda üçlük ikilikten az getirmiyordu")
    if b["tarihce_ustun_yil"] is None:
        ihlaller.append("üçlük hiçbir sezonda ikilikten fazla getirmedi")
    p3 = deney["lig"]["PAR3"]
    if not (p3["kisa_ilk"] > p3["once"] and p3["sonra"] < p3["kisa_son"]):
        ihlaller.append("doğal deney: kısalınca artış / geri gelince düşüş tutmuyor")
    if not (deney["kisalma_artis_sirasi"] == 1 and deney["uzama_azalis_sirasi"] == 1):
        ihlaller.append("doğal deney: en büyük yıllık artış / düşüş değil")
    if not (deney["kisalma_artan"] >= OYBIRLIGI_ESIK * deney["kisalma_n"]
            and deney["uzama_azalan"] >= OYBIRLIGI_ESIK * deney["uzama_n"]):
        ihlaller.append("doğal deney: takımların neredeyse hepsi aynı yönde tepki vermedi")
    pay = artis.set_index("SEZON_YIL")["PAY"]
    if not (pay[deney["ilk"]] > deney["plasebo_maks"]
            and pay[deney["son"] + 1] < deney["plasebo_min"]):
        ihlaller.append("doğal deney: kural sezonları plasebo aralığının dışında değil")
    bk = deney["bolge_kontrol"]
    if not bk["par3"] - bk["bolge_ucluk"] > BOLGE_KONTROL_ESIK:
        ihlaller.append("bölge verisi kısa çizgi sezonunda üçlükleri eksik saymıyor")
    bolge = {x["kod"]: x for x in ayr["bolgeler"]}
    if not (0 < ayr["bilesim"] < ayr["isabet"]):
        ihlaller.append("2P% artışının çoğu bölge içi isabetten gelmiyor")
    if not all(bolge[k]["p_son"] > bolge[k]["p_ilk"] for k in ("POTA_ALTI", "BOYALI")):
        ihlaller.append("pota altında ve boyalı alanda isabet artmadı")
    if not (b["orta_oyuncu_son"] < b["orta_oyuncu_ilk"] and b["orta_ucluk_kesisim_yili"]):
        ihlaller.append("orta mesafeciler azalmadı ya da üçlükçüler onları geçmedi")
    return ihlaller


def _genisleme_degerleri(bulgular: dict[str, Any], deney: dict[str, Any], ayr: dict[str, Any],
                         tarihce: pd.DataFrame, artis: pd.DataFrame, mesafe: pd.DataFrame,
                         ayar: dict[str, Any]) -> dict[str, str]:
    """Yeni bölümlerin metin yer tutucularını hesaplar."""
    from src.saha import MESAFE_ADLARI

    b = bulgular
    t = tarihce.set_index("SEZON_YIL")
    fga_ilk, ustun = int(b["tarihce_fga_ilk_yil"]), int(b["tarihce_ustun_yil"])
    ilk, son = int(deney["ilk"]), int(deney["son"])
    lg = deney["lig"]
    pay = artis.set_index("SEZON_YIL")["PAY"]
    bolge = {x["kod"]: x for x in ayr["bolgeler"]}
    m_ilk, m_son = int(ayar["veri"]["baslangic_yil"]), int(mesafe["SEZON_YIL"].max())
    m0 = mesafe[mesafe["SEZON_YIL"] == m_ilk].set_index("MESAFE")["FGA_PAYI"]
    m1 = mesafe[mesafe["SEZON_YIL"] == m_son].set_index("MESAFE")["FGA_PAYI"]
    mf = (m1 - m0).sort_values()
    kayip, kazanc = str(mf.index[0]), str(mf.index[-1])
    k_tip, azalan = int(b["tip_sayisi"]), int(b["tip_orta_azalan"])
    tip_cumle = (
        "Orta mesafeden atılan şutların payı her tipte düştü: çekilme yalnızca az orta mesafe "
        "atan tiplerin çoğalmasından değil, aynı tipin içindeki şut seçiminden de geliyor."
        if azalan == k_tip else
        f"Orta mesafeden atılan şutların payı {k_tip} tipin {azalan} tanesinde düştü.")
    return {
        "__TEMPO_ILK__": _virgul(b["tempo_ilk"], 1),
        "__TEMPO_SON__": _virgul(b["tempo_son"], 1),
        "__USP_ILK__": _yuzde(b["ucluk_sayi_payi_ilk"]),
        "__USP_SON__": _yuzde(b["ucluk_sayi_payi_son"]),
        "__HUCUM_FARK_MIN__": _yuzde(b["hucum_fark_min"]),
        "__HUCUM_FARK_MAKS__": _yuzde(b["hucum_fark_maks"]),
        "__SUT_FARK__": _yuzde(b["toplam_sut_fark_maks"], 2),
        "__TOV_FARK__": _yuzde(-b["tov_fark_en_dusuk"]),
        "__PTS100_FARK__": _virgul(b["pts100_fark_maks"], 2),
        "__TARIHCE_ILK__": _sezon(int(b["tarihce_ilk_yil"])),
        "__FGA_ILK_SEZON__": _sezon(fga_ilk),
        "__SB3_FGA_ILK__": _virgul(t.loc[fga_ilk, "SUT_BASI_3"], 2),
        "__SB2_FGA_ILK__": _virgul(t.loc[fga_ilk, "SUT_BASI_2"], 2),
        "__TARIHCE_USTUN_YIL__": _sezon(ustun),
        "__ONCE_SEZON__": _sezon(ilk - 1),
        "__KISA_ILK_SEZON__": _sezon(ilk),
        "__KISA_SON_SEZON__": _sezon(son),
        "__DONUS_SEZON__": _sezon(son + 1),
        "__DD_PAR3_ONCE__": _yuzde(lg["PAR3"]["once"]),
        "__DD_PAR3_KISA__": _yuzde(lg["PAR3"]["kisa_ilk"]),
        "__DD_PAR3_KISA_SON__": _yuzde(lg["PAR3"]["kisa_son"]),
        "__DD_PAR3_SONRA__": _yuzde(lg["PAR3"]["sonra"]),
        "__DD_FG3_ONCE__": _yuzde(lg["FG3_PCT"]["once"]),
        "__DD_FG3_KISA__": _yuzde(lg["FG3_PCT"]["kisa_ilk"]),
        "__DD_SB3_ONCE__": _virgul(lg["SUT_BASI_3"]["once"], 2),
        "__DD_SB3_KISA__": _virgul(lg["SUT_BASI_3"]["kisa_ilk"], 2),
        "__DD_KIS_ARTAN__": str(int(deney["kisalma_artan"])),
        "__DD_KIS_N__": str(int(deney["kisalma_n"])),
        "__DD_UZ_AZALAN__": str(int(deney["uzama_azalan"])),
        "__DD_UZ_N__": str(int(deney["uzama_n"])),
        "__DD_DEGISIM_N__": str(int(deney["degisim_sayisi"])),
        "__DD_DEGISIM_ILK__": _sezon(int(deney["degisim_ilk_yil"])),
        "__DD_PLASEBO__": _yuzde(deney["plasebo_ortalama"], 0),
        "__DD_PLASEBO_MIN__": _yuzde(deney["plasebo_min"], 0),
        "__DD_PLASEBO_MAKS__": _yuzde(deney["plasebo_maks"], 0),
        "__DD_PLASEBO_N__": str(int(deney["plasebo_n"])),
        "__DD_PAY_KIS__": _yuzde(float(pay[ilk]), 0),
        "__DD_PAY_UZ__": _yuzde(float(pay[son + 1]), 0),
        "__BK_SEZON__": _sezon(int(deney["bolge_kontrol"]["yil"])),
        "__BK_BOLGE__": _yuzde(deney["bolge_kontrol"]["bolge_ucluk"]),
        "__BK_PAR3__": _yuzde(deney["bolge_kontrol"]["par3"]),
        "__FG2_AYR_ILK__": _yuzde(ayr["fg2_ilk"]),
        "__FG2_AYR_SON__": _yuzde(ayr["fg2_son"]),
        "__AYR_FARK__": _puan(ayr["fark"], 1),
        "__AYR_BILESIM__": _puan(ayr["bilesim"], 1),
        "__AYR_ISABET__": _puan(ayr["isabet"], 1),
        "__AYR_BILESIM_PAY__": _yuzde(ayr["bilesim_payi"], 0),
        "__AYR_ISABET_PAY__": _yuzde(1 - ayr["bilesim_payi"], 0),
        "__POTA_P_ILK__": _yuzde(bolge["POTA_ALTI"]["p_ilk"]),
        "__POTA_P_SON__": _yuzde(bolge["POTA_ALTI"]["p_son"]),
        "__BOYALI_P_ILK__": _yuzde(bolge["BOYALI"]["p_ilk"]),
        "__BOYALI_P_SON__": _yuzde(bolge["BOYALI"]["p_son"]),
        "__MESAFE_KAYIP__": MESAFE_ADLARI[kayip],
        "__MESAFE_KAYIP_ILK__": _yuzde(float(m0[kayip])),
        "__MESAFE_KAYIP_SON__": _yuzde(float(m1[kayip])),
        "__MESAFE_KAZANC__": MESAFE_ADLARI[kazanc],
        "__MESAFE_KAZANC_ILK__": _yuzde(float(m0[kazanc])),
        "__MESAFE_KAZANC_SON__": _yuzde(float(m1[kazanc])),
        "__ORTA_ESIK__": f"{float(ayar['oyuncu_bolge']['mac_basi_esik']):g}",
        "__ORTA_OY_ILK__": str(int(b["orta_oyuncu_ilk"])),
        "__ORTA_OY_SON__": str(int(b["orta_oyuncu_son"])),
        "__UCLUK_OY_ILK__": str(int(b["ucluk_oyuncu_ilk"])),
        "__UCLUK_OY_SON__": str(int(b["ucluk_oyuncu_son"])),
        "__KESISIM_SEZON__": _sezon(int(b["orta_ucluk_kesisim_yili"])),
        "__ORTA_MEDYAN_ILK__": _yuzde(b["orta_pay_medyan_ilk"]),
        "__ORTA_MEDYAN_SON__": _yuzde(b["orta_pay_medyan_son"]),
        "__OB_SATIR__": _binlik(int(b["oyuncu_bolge_satir"])),
        "__TIP_ORTA_CUMLE__": tip_cumle,
    }


def kilometre_taslari(bulgular: dict[str, Any], deney: dict[str, Any], tarihce: pd.DataFrame,
                      orta: pd.DataFrame, esik: str, baslangic: int) -> list[dict[str, Any]]:
    """Tarih bölümündeki zaman çizelgesinin durakları; her metin verilerden hesaplanır.

    Duraklar: çizginin geldiği sezon, şut kayıtlarının başladığı sezon, üçlüğün şut başına
    ilk kez ikilikten fazla getirdiği sezon, kısa çizginin açıldığı ve kapandığı sezonlar,
    ana analizin başladığı sezon, üçlükçülerin orta mesafecileri geçtiği sezon ve son sezon.
    `orta`: orta_mesafe_tarihce.csv; `esik`: maç başı deneme eşiği (metin).
    """
    b = bulgular
    t = tarihce.set_index("SEZON_YIL")
    o = orta.set_index("SEZON_YIL")
    ilk, fga, ust = (int(b["tarihce_ilk_yil"]), int(b["tarihce_fga_ilk_yil"]),
                     int(b["tarihce_ustun_yil"]))
    son = int(b["son_yil"])
    p3 = deney["lig"]["PAR3"]
    kes = b["orta_ucluk_kesisim_yili"]

    def durak(yil: int, baslik: str, metin: str, tur: str = "") -> dict[str, Any]:
        return {"yil": int(yil), "sezon": _sezon(int(yil)), "baslik": baslik, "metin": metin,
                "tur": tur}

    duraklar = [
        durak(ilk, "Üçlük çizgisi geldi",
              f"Sayıların {_yuzde(t.loc[ilk, 'UCLUK_SAYI_PAYI'])} kadarı üçlükten geliyor."),
        durak(fga, "Şut kayıtları başlıyor",
              f"Üçlük isabeti {_yuzde(t.loc[fga, 'FG3_PCT'])}: bir üçlük denemesi "
              f"{_virgul(t.loc[fga, 'SUT_BASI_3'], 2)}, bir ikilik "
              f"{_virgul(t.loc[fga, 'SUT_BASI_2'], 2)} sayı getiriyor."),
        durak(ust, "Üçlük ilk kez daha verimli",
              f"Üçlük {_virgul(t.loc[ust, 'SUT_BASI_3'], 2)}, ikilik "
              f"{_virgul(t.loc[ust, 'SUT_BASI_2'], 2)} sayı getiriyor; şutların yalnızca "
              f"{_yuzde(t.loc[ust, 'PAR3'])} kadarı üçlük."),
        durak(deney["ilk"], "Çizgi kısaldı",
              f"Üçlük payı {_yuzde(p3['once'])} → {_yuzde(p3['kisa_ilk'])}; "
              f"{deney['kisalma_artan']}/{deney['kisalma_n']} takımda arttı.", "deney"),
        durak(int(deney["son"]) + 1, "Çizgi geri geldi",
              f"Üçlük payı {_yuzde(p3['kisa_son'])} → {_yuzde(p3['sonra'])}; "
              f"{deney['uzama_azalan']}/{deney['uzama_n']} takımda düştü.", "deney"),
        durak(baslangic, "Bu analizin başlangıcı",
              f"Şutların {_yuzde(b['par3_ilk'])} kadarı üçlük, "
              f"{_yuzde(b['bolge_pay_ilk']['ORTA'])} kadarı orta mesafe."),
    ]
    if kes is not None and int(kes) in o.index:
        ucluk, orta_n = int(o.loc[kes, "UCLUK_OYUNCU"]), int(o.loc[kes, "ORTA_OYUNCU"])
        duraklar.append(durak(int(kes), "Üçlükçüler orta mesafecileri geçti",
                              f"Maç başı en az {esik} üçlük deneyen {ucluk} oyuncu, en az "
                              f"{esik} orta mesafe deneyen {orta_n}."))
    duraklar.append(durak(son, "Bugün",
                          f"Şutların {_yuzde(b['par3_son'])} kadarı üçlük, "
                          f"{_yuzde(b['bolge_pay_son']['ORTA'])} kadarı orta mesafe; sayıların "
                          f"{_yuzde(b['ucluk_sayi_payi_son'])} kadarı üçlükten."))
    return sorted(duraklar, key=lambda x: x["yil"])


def nokta_betigi(oyuncu_id: int, donemler: dict[str, list[int]]) -> str:
    """Bir oyuncunun şut noktalarını taşıyan betik dosyasının içeriği.

    Sayfa noktaları <script> ile yükler (fetch yerine); böylece site dosyadan (file://) açılsa
    da noktalar görünür. Betik sayfadaki `__oyuncuNokta` fonksiyonunu çağırır.
    """
    govde = json.dumps(donemler, ensure_ascii=False, separators=(",", ":"))
    return f"window.__oyuncuNokta&&window.__oyuncuNokta({int(oyuncu_id)},{govde});\n"


def _metrik(veri: dict[str, Any], hedef: str, kume: str, anahtar: str, ad: str) -> float:
    """`site_verisi` çıktısından bir modelin istenen metriğini (MAE, RMSE, R2) okur."""
    for m in veri["modeller"][hedef]:
        if m["anahtar"] == anahtar:
            return float(m[kume][ad])
    raise KeyError(f"{hedef}/{kume}/{anahtar} metriği yok")


def _mae(veri: dict[str, Any], hedef: str, kume: str, anahtar: str) -> float:
    """`site_verisi` çıktısından bir modelin MAE değerini okur."""
    return _metrik(veri, hedef, kume, anahtar, "MAE")


def shap_payi(veri: dict[str, Any], hedef: str, oznitelik: str = "SEZON_YIL") -> float:
    """Bir özniteliğin, hedefin toplam ortalama |SHAP| değeri içindeki payını (0-1) döndürür."""
    degerler = dict(veri["shap"][hedef])
    return float(degerler[oznitelik]) / sum(float(d) for d in degerler.values())


def karsi_oyuncu_sayisi(veri: dict[str, Any]) -> int:
    """Karşı-olgusal tablosundaki gerçek oyuncu sayısı ("Ortalama oyuncu" satırı hariç)."""
    return sum(1 for r in veri["karsi"] if r["oyuncu"] != ORTALAMA_OYUNCU)


def anlati_kontrol(veri: dict[str, Any], bulgular: dict[str, Any]) -> None:
    """Sayfa metninin dayandığı bulguların verilerde hâlâ doğru olduğunu denetler.

    Metin sabit cümleler içerir ("2000-01'de bile", "LightGBM doğrulamada Ridge'i yener",
    "testte MAE'de Ridge, RMSE ve R²'de LightGBM önde", "tek başına en etkili öznitelik
    SEZON_YIL" gibi). Bunlardan biri tutmuyorsa yanlış bir iddia
    yayımlamamak için tüm ihlalleri listeleyen bir ValueError fırlatılır.
    """
    ihlaller: list[str] = []
    if bulgular.get("esik_ust_yil") != bulgular.get("ilk_yil"):
        ihlaller.append("esik_ust_yil ilk sezon değil; '…'de bile' ifadesi yanlış olur")
    if not bulgular.get("iki_esit_ustun_yillar"):
        ihlaller.append("iki_esit_ustun_yillar boş; 'ikilik üçlüğü yakaladı' ifadesi yanlış olur")
    for hedef in veri["modeller"]:
        lgbm = _mae(veri, hedef, "dog", "lightgbm")
        ridge = _mae(veri, hedef, "dog", "ridge")
        ort = _mae(veri, hedef, "dog", "sezon_ortalamasi")
        if not lgbm < ridge < ort:
            ihlaller.append(f"{hedef}: doğrulamada LightGBM < Ridge < ortalama sırası bozuk")
        t_lgbm = _mae(veri, hedef, "test", "lightgbm")
        t_ridge = _mae(veri, hedef, "test", "ridge")
        if not t_ridge <= t_lgbm <= t_ridge * (1 + BERABERE_ESIK):
            ihlaller.append(f"{hedef}: testte 'Ridge ile kabaca berabere, biraz geride' tutmuyor")
        if not (_metrik(veri, hedef, "test", "lightgbm", "RMSE")
                < _metrik(veri, hedef, "test", "ridge", "RMSE")):
            ihlaller.append(f"{hedef}: testte 'RMSE'de LightGBM önde' tutmuyor")
        if not (_metrik(veri, hedef, "test", "lightgbm", "R2")
                > _metrik(veri, hedef, "test", "ridge", "R2")):
            ihlaller.append(f"{hedef}: testte 'R²'de LightGBM önde' tutmuyor")
        if veri["shap"][hedef][0][0] != "SEZON_YIL":
            ihlaller.append(f"{hedef}: en etkili SHAP özniteliği SEZON_YIL değil")
    ts, fg2 = veri["kismi"]["TS_PCT"], veri["kismi"]["FG2_PCT"]
    if not ts[-1][1] > ts[0][1]:
        ihlaller.append("TS_PCT kısmi bağımlılığı PAR3 ile artmıyor")
    if not fg2[-1][1] < fg2[0][1]:
        ihlaller.append("FG2_PCT kısmi bağımlılığı PAR3 ile azalmıyor")
    ts_fark = [r["hedef"]["TS_PCT"][2] for r in veri["karsi"] if "TS_PCT" in r["hedef"]]
    fg2_fark = [r["hedef"]["FG2_PCT"][2] for r in veri["karsi"] if "FG2_PCT" in r["hedef"]]
    if ts_fark and not (min(ts_fark) < 0 < max(ts_fark)):
        ihlaller.append("karşı-olgusal TS_PCT farklarının yönü oyuncuya göre değişmiyor")
    if fg2_fark and not sum(f < 0 for f in fg2_fark) * 2 > len(fg2_fark):
        ihlaller.append("karşı-olgusal FG2_PCT farkları satırların çoğunda negatif değil")
    if ihlaller:
        raise ValueError("Sayfa metni verilerle çelişiyor: " + "; ".join(ihlaller))


def sablonu_doldur(html: str, degerler: dict[str, str]) -> str:
    """Yer tutucuları değerleriyle değiştirir.

    Şablonda olmayan bir yer tutucu verilirse veya doldurma sonrası `__X__` deseni kalırsa
    ValueError fırlatır.
    """
    for yer_tutucu, deger in degerler.items():
        if yer_tutucu not in html:
            raise ValueError(f"Şablonda yer tutucu yok: {yer_tutucu}")
        html = html.replace(yer_tutucu, deger)
    kalan = sorted(set(YER_TUTUCU_DESENI.findall(html)))
    if kalan:
        raise ValueError(f"Doldurulmamış yer tutucular: {', '.join(kalan)}")
    return html


def _degerler(veri: dict[str, Any], bulgular: dict[str, Any], lig: pd.DataFrame,
              hacim: pd.DataFrame, tipler: dict[str, Any], ayar: dict[str, Any]) -> dict[str, str]:
    """Şablondaki metin yer tutucularının değerlerini rapor ve ayar dosyalarından hesaplar."""
    lig = lig.sort_values("SEZON_YIL")
    ilk, son = lig.iloc[0], lig.iloc[-1]
    hacim = hacim.sort_values("SEZON_YIL")
    esik_sutunlari = [s for s in hacim.columns if s.startswith("ESIK_")]
    orta = esik_sutunlari[len(esik_sutunlari) // 2]
    seriler = tipler["paylar"]["seriler"]
    degisim = {ad: pay[-1] - pay[0] for ad, pay in seriler.items()}
    artan, azalan = max(degisim, key=degisim.get), min(degisim, key=degisim.get)
    kismi_ts, kismi_fg2 = veri["kismi"]["TS_PCT"], veri["kismi"]["FG2_PCT"]
    ts_fark = [abs(r["hedef"]["TS_PCT"][2]) for r in veri["karsi"] if "TS_PCT" in r["hedef"]]
    bolme, filtre = ayar["bolme"], ayar["filtre"]
    k_min, k_max = ayar["tipler"]["k_araligi"]
    return {
        "__PAR3_ILK__": _yuzde(bulgular["par3_ilk"]),
        "__PAR3_SON__": _yuzde(bulgular["par3_son"]),
        "__FG3A100_ILK__": _virgul(bulgular["fg3a100_ilk"], 1),
        "__FG3A100_SON__": _virgul(bulgular["fg3a100_son"], 1),
        "__ESIK_YIL__": _sezon(int(bulgular["esik_ust_yil"])),
        "__SATIR__": _binlik(int(bulgular["satir"])),
        "__N_FILTRELI__": _binlik(int(bulgular["oyuncu_sezon_filtreli"])),
        "__K__": str(int(tipler["k"])),
        "__NOTEBOOK_URL__": str(ayar["site"]["notebook_url"]),
        "__FANTEZI_URL__": str(ayar["site"]["fantezi_url"]),
        "__ALT_UST_URL__": str(ayar["site"]["alt_ust_url"]),
        "__IKI_USTUN_YILLAR__": _sezon_listesi(bulgular["iki_esit_ustun_yillar"]),
        "__ILK_SEZON__": _sezon(int(bulgular["ilk_yil"])),
        "__SON_SEZON__": _sezon(int(bulgular["son_yil"])),
        "__SB2_ILK__": _virgul(ilk["SUT_BASI_2"], 2),
        "__SB3_ILK__": _virgul(ilk["SUT_BASI_3"], 2),
        "__SB2_SON__": _virgul(son["SUT_BASI_2"], 2),
        "__SB3_SON__": _virgul(son["SUT_BASI_3"], 2),
        "__TS_ILK__": _yuzde(ilk["TS_PCT"]),
        "__TS_SON__": _yuzde(son["TS_PCT"]),
        "__PTS100_ILK__": _virgul(ilk["PTS_100"], 1),
        "__PTS100_SON__": _virgul(son["PTS_100"], 1),
        "__HACIM_ESIK__": orta.removeprefix("ESIK_"),
        "__HACIM_ILK__": str(int(hacim[orta].iloc[0])),
        "__HACIM_SON__": str(int(hacim[orta].iloc[-1])),
        "__SILUET__": _virgul(float(tipler["silhouette"][str(tipler["k"])]), 2),
        "__ARTAN_TIP__": artan,
        "__ARTAN_ILK__": _yuzde(seriler[artan][0], 0),
        "__ARTAN_SON__": _yuzde(seriler[artan][-1], 0),
        "__AZALAN_TIP__": azalan,
        "__AZALAN_ILK__": _yuzde(seriler[azalan][0], 0),
        "__AZALAN_SON__": _yuzde(seriler[azalan][-1], 0),
        "__TS_DOG_LGBM__": _puan(_mae(veri, "TS_PCT", "dog", "lightgbm")),
        "__TS_DOG_RIDGE__": _puan(_mae(veri, "TS_PCT", "dog", "ridge")),
        "__TS_DOG_ORT__": _puan(_mae(veri, "TS_PCT", "dog", "sezon_ortalamasi")),
        "__TS_TEST_LGBM__": _puan(_mae(veri, "TS_PCT", "test", "lightgbm")),
        "__TS_TEST_RIDGE__": _puan(_mae(veri, "TS_PCT", "test", "ridge")),
        "__KISMI_TS_ILK__": _yuzde(kismi_ts[0][1]),
        "__KISMI_TS_SON__": _yuzde(kismi_ts[-1][1]),
        "__KISMI_FG2_ILK__": _yuzde(kismi_fg2[0][1]),
        "__KISMI_FG2_SON__": _yuzde(kismi_fg2[-1][1]),
        "__KISMI_X_SON__": _yuzde(kismi_ts[-1][0], 0),
        "__ARTIS__": _virgul(float(ayar["verim"]["karsi_olgusal_artis"]) * 100, 0),
        "__KARSI_TS_MAKS__": _puan(max(ts_fark), 1) if ts_fark else "0",
        "__MIN_GP__": str(filtre["min_gp"]),
        "__MIN_DK__": str(filtre["min_dakika"]),
        "__FTA_KATSAYI__": _virgul(float(ayar["lig"]["hucum_fta_katsayi"]), 2),
        "__K_MIN__": str(k_min),
        "__K_MAX__": str(k_max),
        "__EGITIM_SON__": _sezon(int(bolme["egitim_son_yil"])),
        "__DOG_ILK__": _sezon(int(bolme["dogrulama_yillari"][0])),
        "__DOG_SON__": _sezon(int(bolme["dogrulama_yillari"][1])),
        "__TEST_ILK__": _sezon(int(bolme["test_yillari"][0])),
        "__TEST_SON__": _sezon(int(bolme["test_yillari"][1])),
        "__SHAP_TS_PAY__": _yuzde(shap_payi(veri, "TS_PCT"), 0),
        "__SHAP_FG2_PAY__": _yuzde(shap_payi(veri, "FG2_PCT"), 0),
        "__KARSI_N__": str(karsi_oyuncu_sayisi(veri)),
        "__KARSI_SATIR__": str(len(veri["karsi"])),
        "__KARSI_FG2_AZALAN__": str(sum(1 for r in veri["karsi"]
                                        if r["hedef"].get("FG2_PCT", [0, 0, 0])[2] < 0)),
    }


def site_olustur() -> Path:
    """Şablonu doldurup analiz sayfasını (`site_yolu()`) yazar ve yolunu döndürür.

    Şablonda zorunlu bir yer tutucu yoksa, doldurma sonrası yer tutucu kalırsa veya sayfa
    metni verilerle çelişiyorsa (`anlati_kontrol`) ValueError fırlatır ve dosya yazmaz.
    """
    html = (SITE_DIZIN / "sablon.html").read_text(encoding="utf-8")
    eksik = [y for y in YER_TUTUCULAR if y not in html]
    if eksik:
        raise ValueError(f"Şablonda yer tutucu yok: {', '.join(eksik)}")

    ayar = ayarlari_yukle()
    r = yol_al("raporlar", ayar)
    lig = pd.read_csv(r / "lig_sezon.csv")
    hacim = pd.read_csv(r / "hacim.csv")
    liderler = pd.read_csv(r / "donem_liderleri.csv")
    tipler = json.loads((r / "tipler.json").read_text(encoding="utf-8"))
    metrik = json.loads((r / "verim_metrikler.json").read_text(encoding="utf-8"))
    karsi = json.loads((r / "karsi_olgusal.json").read_text(encoding="utf-8"))
    bulgular = json.loads((r / "bulgular.json").read_text(encoding="utf-8"))

    # Harita ana aralıktan önceki (kısa çizgi sonrası) sezonları da gösterir; metin 2000'den.
    from src.saha import bolge_donem_tablosu

    erken = pd.read_csv(r / "bolge_erken_sezon.csv")
    bolge_donem_ana = pd.read_csv(r / "bolge_donem.csv")
    saha = saha_verisi(
        pd.concat([erken, pd.read_csv(r / "bolge_sezon.csv")], ignore_index=True),
        pd.concat([bolge_donem_tablosu(erken, int(erken["SEZON_YIL"].nunique())), bolge_donem_ana],
                  ignore_index=True),
        ayar["saha"]["renk_esikleri"])
    saha["ana_ilk"] = saha["yillar"].index(int(ayar["veri"]["baslangic_yil"]))

    tarihce = pd.read_csv(r / "lig_tarihce.csv")
    deney = json.loads((r / "dogal_deney.json").read_text(encoding="utf-8"))
    ayr = json.loads((r / "iki_sayilik_ayristirma.json").read_text(encoding="utf-8"))
    artis = pd.read_csv(r / "takim_artis_paylari.csv")
    pencere = pd.read_csv(r / "kisa_cizgi_pencere.csv")
    mesafe = pd.read_csv(r / "mesafe_sezon.csv")

    # Grafikler ana aralıktan önceki sezonları da gösterir; metin değerleri ana aralıktan (K-046).
    hacim_tarihce = pd.read_csv(r / "hacim_tarihce.csv")
    veri = site_verisi(lig, hacim_tarihce, liderler, tipler, metrik, karsi)
    anlati_kontrol(veri, bulgular)
    ihlaller = (saha_anlati_kontrol(saha, bulgular)
                + genisleme_anlati_kontrol(bulgular, deney, ayr, tarihce, artis))
    if ihlaller:
        raise ValueError("Sayfa metni verilerle çelişiyor: " + "; ".join(ihlaller))
    veri["iki_ustun"] = [int(y) for y in bulgular["iki_esit_ustun_yillar"]]
    veri["saha"] = saha
    bolge_sezon = pd.concat([erken, pd.read_csv(r / "bolge_sezon.csv")], ignore_index=True)
    veri["oyuncu_harita"], noktalar = oyuncu_noktalarini_ayir(oyuncu_haritasi_verisi(
        pd.read_csv(r / "harita_oyunculari.csv"), pd.read_csv(r / "oyuncu_bolge.csv"),
        pd.read_csv(r / "oyuncu_sut_ornek.csv"), bolge_sezon))
    veri["tarihce"] = tarihce_verisi(tarihce)
    veri["deney"] = deney_verisi(
        deney, artis, pencere, tarihce[tarihce["SEZON_YIL"].isin(pencere["SEZON_YIL"].unique())])
    veri["mesafe"] = mesafe_verisi(mesafe)
    orta_tarihce = pd.read_csv(r / "orta_mesafe_tarihce.csv")
    tip_tarihce = pd.read_csv(r / "tip_paylari_tarihce.csv").sort_values("SEZON_YIL")
    veri["tipler"]["yillar"] = [int(y) for y in tip_tarihce["SEZON_YIL"]]
    for seri in veri["tipler"]["seriler"]:
        seri["pay"] = _yuvarla(tip_tarihce[seri["ad"]])
    veri["zaman"] = kilometre_taslari(
        bulgular, deney, tarihce, orta_tarihce,
        f"{float(ayar['oyuncu_bolge']['mac_basi_esik']):g}", int(ayar["veri"]["baslangic_yil"]))
    veri["orta"] = dict(orta_verisi(orta_tarihce),
                        esik=f"{float(ayar['oyuncu_bolge']['mac_basi_esik']):g}")
    veri["ayristirma"] = {k: ayr[k] for k in ("ilk", "son", "fg2_ilk", "fg2_son", "bilesim",
                                               "isabet")}
    veri["foto"] = str(ayar["site"]["foto_url"])
    degerler = _degerler(veri, bulgular, lig, hacim, tipler, ayar)
    degerler.update(_saha_degerleri(saha, bulgular))
    degerler.update(_genisleme_degerleri(bulgular, deney, ayr, tarihce, artis, mesafe, ayar))
    degerler["__SAHA_ILK_SEZON__"] = _sezon(int(saha["yillar"][0]))
    degerler["__TIP_ERKEN_ILK__"] = _sezon(int(veri["tipler"]["yillar"][0]))
    degerler["__TIP_ERKEN_SON__"] = _sezon(int(ayar["veri"]["baslangic_yil"]) - 1)
    degerler["__ORNEK_SUT__"] = str(int(ayar["oyuncu_harita"]["ornek_sut"]))
    degerler["__MIN_DONEM_SUT__"] = str(int(ayar["oyuncu_harita"]["min_donem_sut"]))
    # "</" dizisi <script> bloğunu erken kapatmasın diye kaçışlanır (JSON'da "\/" geçerlidir).
    # allow_nan=False: NaN geçerli JSON değildir; sayfaya sessizce yazılmak yerine hata verir.
    veri_json = json.dumps(veri, ensure_ascii=False, allow_nan=False)
    degerler["__VERI__"] = veri_json.replace("</", "<\\/")
    html = sablonu_doldur(html, degerler)

    # Tarayıcıda doğrudan açılabilsin diye tam belge iskeleti (charset olmadan Türkçe bozulur).
    bas, govde = html.split("</style>", 1)
    html = (
        '<!doctype html>\n<html lang="tr">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        f"{bas}</style>\n</head>\n<body>{govde}\n</body>\n</html>\n"
    )
    # Oyuncu şut noktaları sayfaya gömülmez; oyuncu seçilince site/oyuncular/<id>.js betikle
    # yüklenir (fetch değil: sayfa dosyadan açıldığında da çalışsın diye).
    nokta_dizini = SITE_DIZIN / "oyuncular"
    nokta_dizini.mkdir(exist_ok=True)
    for eski in [*nokta_dizini.glob("*.json"), *nokta_dizini.glob("*.js")]:
        eski.unlink()
    for oyuncu_id, donemler in noktalar.items():
        (nokta_dizini / f"{oyuncu_id}.js").write_text(
            nokta_betigi(oyuncu_id, donemler), encoding="utf-8", newline="\n")
    yol = site_yolu()
    yol.write_text(html, encoding="utf-8", newline="\n")
    LOG.info("Site yazıldı: %s (%d sezon, %d tip)", yol, len(veri["lig"]["yillar"]),
             veri["tipler"]["k"])
    return yol


def main() -> None:
    """Analiz sayfasını (`site_yolu()`) üretir."""
    site_olustur()


if __name__ == "__main__":
    loglama_kur()
    main()
