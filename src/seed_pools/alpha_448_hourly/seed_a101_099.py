"""Alpha#99 (Kakushadze 2016): ((rank(correlation(sum(((high + low) / 2), 19.8975), sum(adv60, 19.8975), 8.8136)) < rank(correlation(low, volume, 6.28259))) * -1).

Data: high, low, volume, value (adv60).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv60 = TS_MEAN(val, 600)
    lhs = RANK(TS_CORR(TS_SUM((h + lo) / 2, 190), TS_SUM(adv60, 190), 80))
    rhs = RANK(TS_CORR(lo, v, 60))
    return (lhs < rhs).astype(float) * -1.0  # минус булев: корреляция середины диапазона/adv vs low/volume
