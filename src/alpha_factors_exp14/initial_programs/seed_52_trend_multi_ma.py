"""Seed #52 (L. Technical): multi-horizon trend agreement (Han-Zhou-Zhu 2016 Trend Factor).

Price measured against its own moving averages at MANY horizons at once: when the short,
medium and long MAs all sit below the price, trends at every frequency agree. The original
trend factor (JFE 2016) earns 1.63%/mo (t=13.6) versus 0.79% for plain momentum and stayed
POSITIVE through 2008 (+0.75%/mo while the market lost 2%/mo) — a crisis-defensive trend
measure, which suits Calmar. Seed version: equal-weight rank blend across horizons instead of
the paper's fitted cross-sectional regression (the combiner/evolution can learn weights).
Data: adj_close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")            # скорректированные цены
    blend = None
    for lag in (5, 10, 20, 50, 100, 200, 400):          # семь горизонтов скользящих средних
        sig = RANK(px / TS_MEAN(px, lag) - 1.0)         # ранг отклонения цены от MA этого горизонта
        blend = sig if blend is None else blend + sig   # равновзвешенная сумма рангов по горизонтам
    return blend / 7.0                                  # среднее: согласие трендов всех частот — наверху
