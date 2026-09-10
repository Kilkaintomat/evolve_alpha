"""Alpha#77 (Kakushadze 2016): min(rank(decay_linear(((((high + low) / 2) + high) - (vwap + high)), 20.0451)), rank(decay_linear(correlation(((high + low) / 2), adv40, 3.1614), 5.64125))).

Data: high, low, vwap, value (adv40).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, DECAYLINEAR
from seed_pools.ops import LESS


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv40 = TS_MEAN(val, 400)
    a = RANK(DECAYLINEAR(((h + lo) / 2 + h) - (vw + h), 200))
    mid = (h + lo) / 2
    corr3 = mid.rolling(30, min_periods=30).corr(adv40, pairwise=False)  # 3-дн. корр. (окно<5, инлайн)
    b = RANK(DECAYLINEAR(corr3, 50))
    return LESS(a, b)  # минимум сглаженной позиции середины диапазона и корреляции с оборотом
