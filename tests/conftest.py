"""Sentetik veri fixture'ları: birim testleri ağ ve gerçek veri olmadan çalışır."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

TAKIMLAR = ["ATL", "BOS", "LAL", "GSW", "MIA", "NYK", "CHI", "SAS"]


def sentetik_oyuncu_sezon(oyuncu_sayisi: int = 300, tohum: int = 42) -> pd.DataFrame:
    """Birleşik ham veri sözleşmesine uyan sentetik oyuncu-sezon tablosu üretir.

    Kariyerler 2000-2025 arasına rastgele yayılır; bazı oyuncuların sezon boşlukları vardır.
    Tutarlılık: FGM <= FGA, FG3M <= FG3A <= FGA, FTM <= FTA, REB = OREB + DREB.
    Satırların yaklaşık %5'inde USG_PCT eksiktir; birkaç satırda FGA = 0'dır.
    """
    rng = np.random.default_rng(tohum)
    satirlar = []
    for pid in range(1, oyuncu_sayisi + 1):
        bas = int(rng.integers(2000, 2024))
        uzunluk = int(rng.integers(1, 12))
        yas0 = int(rng.integers(19, 30))
        yetenek = float(rng.uniform(0.3, 0.9))
        yillar = [y for y in range(bas, min(bas + uzunluk, 2026))]
        if len(yillar) > 3 and rng.random() < 0.3:
            yillar.pop(int(rng.integers(1, len(yillar) - 1)))  # sezon boşluğu
        takim = TAKIMLAR[int(rng.integers(0, len(TAKIMLAR)))]
        for yil in yillar:
            yas = yas0 + (yil - bas)
            if rng.random() < 0.15:
                takim = TAKIMLAR[int(rng.integers(0, len(TAKIMLAR)))]
            dakika = float(np.clip(rng.normal(22, 8), 0, 42))
            pts_36 = yetenek * 30 * (1 - 0.004 * (yas - 27) ** 2) + rng.normal(0, 1.5)
            pts = max(0.0, pts_36 * dakika / 36)
            fga = round(pts / 1.1 + rng.uniform(0, 1), 1)
            if rng.random() < 0.01:
                fga = 0.0  # hiç şut atmayan satır (sıfıra bölme durumu)
            fg3a = round(fga * rng.uniform(0, 0.5), 1)
            fgm = round(fga * rng.uniform(0.35, 0.6), 1)
            fg3m = round(fg3a * rng.uniform(0.2, 0.45), 1)
            fta = round(pts * rng.uniform(0.1, 0.35), 1)
            ftm = round(fta * rng.uniform(0.6, 0.9), 1)
            oreb = round(rng.uniform(0, 3), 1)
            dreb = round(rng.uniform(0, 8), 1)
            satirlar.append(
                {
                    "PLAYER_ID": pid,
                    "PLAYER_NAME": f"Oyuncu {pid}",
                    "TEAM_ID": 1610612737 + TAKIMLAR.index(takim),
                    "SEZON_YIL": yil,
                    "TEAM_ABBREVIATION": takim,
                    "AGE": float(yas),
                    "GP": int(rng.integers(1, 83)),
                    "MIN": round(dakika, 1),
                    "FGM": min(fgm, fga),
                    "FGA": fga,
                    "FG3M": min(fg3m, fg3a),
                    "FG3A": min(fg3a, fga),
                    "FTM": min(ftm, fta),
                    "FTA": fta,
                    "OREB": oreb,
                    "DREB": dreb,
                    "REB": round(oreb + dreb, 1),
                    "AST": round(rng.uniform(0, 8), 1),
                    "TOV": round(rng.uniform(0, 3), 1),
                    "STL": round(rng.uniform(0, 2), 1),
                    "BLK": round(rng.uniform(0, 2), 1),
                    "PF": round(rng.uniform(0, 4), 1),
                    "PTS": round(pts, 1),
                    "PLUS_MINUS": round(rng.normal(0, 3), 1),
                    "USG_PCT": round(rng.uniform(0.1, 0.35), 3),
                    "TS_PCT": round(rng.uniform(0.45, 0.65), 3),
                    "EFG_PCT": round(rng.uniform(0.4, 0.6), 3),
                    "AST_PCT": round(rng.uniform(0.05, 0.35), 3),
                    "REB_PCT": round(rng.uniform(0.03, 0.2), 3),
                    "PIE": round(rng.uniform(0.0, 0.2), 3),
                    "PACE": round(rng.uniform(90, 102), 2),
                    "OFF_RATING": round(rng.uniform(95, 120), 1),
                    "DEF_RATING": round(rng.uniform(95, 120), 1),
                }
            )
    df = pd.DataFrame(satirlar).sort_values(["PLAYER_ID", "SEZON_YIL"]).reset_index(drop=True)
    eksik = rng.random(len(df)) < 0.05
    df.loc[eksik, "USG_PCT"] = np.nan
    return df


@pytest.fixture
def sentetik_veri() -> pd.DataFrame:
    """Sentetik oyuncu-sezon tablosu (ham veri sütunlarıyla)."""
    return sentetik_oyuncu_sezon()
