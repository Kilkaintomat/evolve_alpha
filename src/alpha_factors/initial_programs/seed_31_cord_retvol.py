"""Seed #31 (E. Price-volume): return / volume-change correlation (Qlib Alpha158 CORD).

Rolling correlation of the daily return with the log volume ratio: price rising on FALLING
relative volume reads as quiet accumulation, rising on exploding volume as crowd-chasing.
Sign follows the WorldQuant #2/#13 convention (long negative correlation). Fast decay.
Data: ret, volume.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_CORR, LOG, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")     # дневные доходности
    vol = panel["volume"].unstack("secid")  # объёмы в штуках
    dlv = LOG(vol / SHIFT(vol, 1))          # лог-изменение объёма день к дню
    corr = TS_CORR(ret, dlv, 10)            # 10-дневная корреляция хода цены с изменением объёма
    return -RANK(corr)                      # минус ранг: рост без раздувания объёма — наверху
