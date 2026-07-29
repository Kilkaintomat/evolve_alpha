"""Seed #42 (C. Value): dividend-season anticipation from the payout calendar habit.

MOEX dividends cluster (summer season) and names run up INTO their expected ex-dates. Without
a forward calendar (that would be look-ahead) the expectation comes from history: dividends
this stock paid in the SAME calendar month over past years, scaled by price. Names entering
their historical dividend month rank high. Causal: only past payouts are used.
Data: dividend, close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    div = panel["dividend"].unstack("secid")               # дивиденды на акцию по экс-датам (0 в торговые дни без выплаты; NaN у неторгуемых имён — point-in-time)
    close = panel["close"].unstack("secid")                # цены в тех же единицах, что и дивиденд (обе колонки на sf), поэтому div/close это доходность выплаты
    dy = div / close                                       # дневная дивдоходность в момент выплаты
    parts = []
    for m in range(1, 13):                                 # для каждого календарного месяца отдельно:
        sub = dy[dy.index.month == m]                      # только дни этого месяца (прошлые годы)
        hist = sub.rolling(84, min_periods=21).sum().shift(22)  # сумма выплат месяца за ~4 прошлых года, без текущего
        parts.append(hist)
    season = pd.concat(parts).sort_index()                 # склейка: на каждую дату — «привычка» её месяца
    return RANK(season)                                    # ранг: входящие в свой дивидендный сезон — наверху
