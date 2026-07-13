"""Seed #60 (L. Technical): SLOW quiet-accumulation Alpha#6 (smoothed #24).

Same mechanism as seed #24 (Kakushadze Alpha#6: price up on FALLING volume = quiet
accumulation, bullish; price up on exploding volume = crowd-chasing, bearish), but the raw
10-day correlation flips too fast (~160x/yr). Here the correlation window is monthly and
the signal is decay-smoothed: persistent quiet accumulation over weeks, the tempo the ТЗ
execution can capture. Data: open, volume.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_CORR, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")      # цены открытия
    v = panel["volume"].unstack("secid")    # объёмы в штуках
    corr = TS_CORR(o, v, 21)                # месячная корреляция цены открытия и объёма
    return RANK(DECAYLINEAR(-corr, 15))     # минус corr, сглажено: тихое накопление — наверху
