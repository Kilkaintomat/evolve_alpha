"""Seed #22 (L. Technical): price versus moving average (Brock-Lakonishok-LeBaron 1992).

Price above its trailing 50-bar average is a trend signal, kin to momentum and the 52w-high.
Long above-MA names. Weeks-to-months horizon. Data: adj_close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")   # скорректированные цены (даты x бумаги)
    gap = px / TS_MEAN(px, 50) - 1.0           # отклонение цены от её 50-дневной средней
    return RANK(gap)                           # ранг по сечению: выше средней — выше рейтинг
