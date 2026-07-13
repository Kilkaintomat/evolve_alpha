"""Seed #36 (M. Overnight): intraday-minus-overnight persistence (Lou-Polk-Skouras 2019).

Splits the close-to-close return into overnight (open / prior close) and intraday
(close / open) legs; the smoothed spread forecasts subsequent performance ("tug of war"
between overnight sentiment demand and intraday institutional flow). Impossible without the
open, an axis no other seed family touches. Long names whose gains came intraday. Overnight
legs across ex-dividend dates carry the dividend gap (raw prices), a few noisy bars per
name-year. Medium decay. Data: open, close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, EMA, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")        # цены открытия
    c = panel["close"].unstack("secid")       # цены закрытия
    overnight = o / SHIFT(c, 1) - 1.0         # ночной гэп: открытие к вчерашнему закрытию
    intraday = c / o - 1.0                    # внутридневной ход: закрытие к открытию
    spread = EMA(intraday, 21) - EMA(overnight, 21)  # сглаженная разница: кто делает доходность — день или ночь
    return RANK(spread)                       # ранг: «дневные» бумаги (институциональный поток) — наверху
