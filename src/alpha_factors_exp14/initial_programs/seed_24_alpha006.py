"""Seed #24 (L. Technical): formulaic Alpha#6 (Kakushadze 2016 / WorldQuant).

Alpha#6 = -correlation(open, volume, 10): price drifting up on FALLING volume reads as quiet
accumulation (bullish), price up on exploding volume as crowd-chasing (bearish). Fast-medium
decay. Data: open, volume.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")      # цены открытия
    v = panel["volume"].unstack("secid")    # объёмы в штуках
    corr = TS_CORR(o, v, 10)                # 10-дневная корреляция цены открытия и объёма по каждой бумаге
    return RANK(-corr)                      # минус corr и ранг: «тихое накопление» — наверху
