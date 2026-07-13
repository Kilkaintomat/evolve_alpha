"""Seed #58 (M. Overnight): SLOW intraday-minus-overnight tug of war (smoothed #36).

Same decomposition as seed #36 (Lou-Polk-Skouras 2019: intraday leg = institutional flow,
overnight leg = sentiment demand), but the 21-bar EMA spread still jitters the ranks daily
(~100x/yr). Here both legs are averaged over a quarter and the spread is decay-smoothed:
the classification "day-money name vs night-money name" is a slow structural property, and
the slow version is what a t+1 book can hold. Overnight legs across ex-dividend dates carry
the dividend gap (raw prices), a few noisy bars per name-year. Data: open, close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, EMA, SHIFT, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")        # цены открытия
    c = panel["close"].unstack("secid")       # цены закрытия
    overnight = o / SHIFT(c, 1) - 1.0         # ночной гэп: открытие к вчерашнему закрытию
    intraday = c / o - 1.0                    # внутридневной ход: закрытие к открытию
    spread = EMA(intraday, 63) - EMA(overnight, 63)  # квартальные ноги: структурное свойство бумаги
    return RANK(DECAYLINEAR(spread, 15))      # дополнительное сглаживание рангового входа
