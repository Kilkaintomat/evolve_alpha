"""Seed #16 (H. Liquidity): turnover ratio (Datar-Naik-Radcliffe 1998).

Turnover = shares traded / shares outstanding; persistently high turnover marks glamour and
speculative demand and predicts LOWER returns (famously strong in retail-heavy markets).
Long low turnover. Data: turnover (volume / ISSUESIZE, precomputed in the panel).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    turn = panel["turnover"].unstack("secid")   # дневная оборачиваемость: объём к числу акций
    avg = TS_MEAN(turn, 21)                     # средняя за месяц (сглаживаем всплески)
    return -RANK(avg)                           # минус ранг: тихие бумаги наверху, «хайповые» внизу
