"""Alpha#95 (Kakushadze 2016): (rank((open - ts_min(open, 12.4105))) < Ts_Rank((rank(correlation(sum(((high + low) / 2), 19.1351), sum(adv40, 19.1351), 12.8742))^5), 11.7584)).

Data: open, high, low, value (adv40).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_MIN, TS_SUM, TS_RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv40 = TS_MEAN(val, 400)
    lhs = RANK(o - TS_MIN(o, 120))  # floor(12.41)=12
    inner = RANK(TS_CORR(TS_SUM((h + lo) / 2, 190), TS_SUM(adv40, 190), 120)) ** 5
    rhs = TS_RANK(inner, 110)  # floor(11.76)=11
    return (lhs < rhs).astype(float)  # булев: позиция open к минимуму против корреляции середины диапазона
