"""Seed #33 (L. Technical): signed trend quality (Qlib Alpha158 RSQR + BETA).

R-squared of the log-price path against time measures how CLEAN the trend is, an axis
orthogonal to trend size; signing it by the slope gives one number: clean uptrend high, clean
downtrend low, choppy names near zero. A regression cousin of frog-in-the-pan (#26) that also
favors smooth equity paths (Calmar-friendly). Long clean uptrends. Data: adj_close.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, CORR, REGBETA, SIGN, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = LOG(panel["adj_close"].unstack("secid"))                    # лог-цены (даты x бумаги)
    ramp = pd.Series(np.arange(len(px.index), dtype=float), index=px.index)  # «время»: 0,1,2,... по датам
    r = CORR(px, ramp, 63)                                           # корреляция цены со временем за квартал
    slope = REGBETA(px, ramp, 63)                                    # наклон тренда (знак направления)
    return RANK(SIGN(slope) * r ** 2)                                # R² со знаком наклона: чистый ап-тренд — наверху
