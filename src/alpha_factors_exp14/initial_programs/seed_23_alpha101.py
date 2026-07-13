"""Seed #23 (L. Technical): smoothed Alpha#101 (Kakushadze 2016 / WorldQuant).

The intraday pressure (close - open) / (high - low): closes near the high mean buyers pressed
into the close. The raw one-day alpha dies under the ТЗ execution (decide t, fill t+1: the
signal decays before the fill), so the seed trades its DECAYLINEAR-smoothed 10-day trend, a
persistent accumulation measure the book can actually capture. Data: open, high, low, close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")             # цены открытия
    c = panel["close"].unstack("secid")            # цены закрытия
    h = panel["high"].unstack("secid")             # максимумы дня
    lo = panel["low"].unstack("secid")             # минимумы дня
    press = (c - o) / ((h - lo) + 1e-3)            # внутридневное давление: закрытие у хая ~ +1, у лоя ~ -1
    return RANK(DECAYLINEAR(press, 10))            # линейно-взвешенное среднее за 10 дней и ранг: устойчивое накопление
