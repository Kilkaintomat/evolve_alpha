"""Seed #51 (G. Path quality): the stock's own trailing Calmar (return over own drawdown).

Ranks names by exactly what the portfolio objective rewards: trailing-year return divided by
the deepest drawdown along the way (an Ulcer-style path-quality sort; cf. Atilgan et al. 2020,
where high past MDD predicts underperformance). Smooth compounders top the ranking, crash-prone
rockets sink even with the same total return. Slow decay, stable ranking. Data: adj_close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")     # скорректированные цены
    year_ret = px / px.shift(252) - 1.0          # доходность за трейлинг-год
    peak = TS_MAX(px, 252)                       # бегущий годовой максимум
    dd = 1.0 - px / peak                         # текущая просадка от максимума
    mdd = TS_MAX(dd, 252).clip(lower=0.02)       # глубочайшая просадка за год (пол 2%, чтобы не делить на ~0)
    return RANK(year_ret / mdd)                  # свой Calmar: ровный рост без ям — наверху
