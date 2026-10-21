"""Seed #1 (A. Momentum): 12-1 price momentum (Jegadeesh-Titman 1993; Carhart 1997 UMD).

Cumulative return over the last 12 months, skipping the most recent month, positively predicts
the next 3-12 months: markets underreact and news diffuses gradually. Skipping the last month
removes the short-term reversal. Long past winners. Slow decay.
Data: adj_close. Sign: higher 12-1 return -> higher factor.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")   # скорректированные цены: строки — даты, колонки — бумаги
    mom = px.shift(21) / px.shift(252) - 1.0   # доходность с t-252 по t-21: год без последнего месяца
    return RANK(mom)                           # ранг по сечению в (0,1]: 1 — сильнейший импульс
