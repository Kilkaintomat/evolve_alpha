"""Alpha#32 (Kakushadze 2016): (scale(((sum(close, 7) / 7) - close)) + (20 * scale(correlation(vwap, delay(close, 5), 230)))).

Data: close, vwap.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import SCALE, TS_SUM, SHIFT, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    return SCALE(TS_SUM(c, 70) / 7 - c) + 20.0 * SCALE(TS_CORR(vw, SHIFT(c, 50), 2300))  # реверсал к недельному среднему плюс долгая связь vwap с лагом close
