"""Seed #43 (K. Seasonality): same-calendar-month seasonality (Heston-Sadka 2008).

A stock's average return in the same calendar month of PAST years predicts its return this
month: cross-sectional seasonality persists for up to 20 annual lags. On a short panel the
estimate is noisy, so it averages ~4 past years. The mechanism (calendar habit) is orthogonal
to every price-path seed. Causal: the current month's own days are excluded via the shift.
Data: ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                    # дневные доходности
    parts = []
    for m in range(1, 13):                                 # помесячная разбивка истории:
        sub = ret[ret.index.month == m]                    # все дни календарного месяца m
        hist = sub.rolling(84, min_periods=21).mean().shift(22)  # средняя доходность месяца m в прошлые годы (от 1 года истории)
        parts.append(hist)
    season = pd.concat(parts).sort_index()                 # на каждую дату — сезонная «норма» её месяца
    return RANK(season)                                    # ранг: исторически сильный месяц бумаги — наверху
