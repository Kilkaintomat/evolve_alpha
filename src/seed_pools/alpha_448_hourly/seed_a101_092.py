"""Alpha#92 (Kakushadze 2016): min(Ts_Rank(decay_linear(((((high + low) / 2) + close) < (low + open)), 14.7221), 18.8683), Ts_Rank(decay_linear(correlation(rank(low), rank(adv30), 7.58555), 6.94024), 6.80584)).

Data: open, close, high, low, value (adv30).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, DECAYLINEAR, TS_CORR
from seed_pools.ops import LESS


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv30 = TS_MEAN(val, 300)
    cond = (((h + lo) / 2 + c) < (lo + o)).astype(float)
    a = TS_RANK(DECAYLINEAR(cond, 140), 180)
    b = TS_RANK(DECAYLINEAR(TS_CORR(RANK(lo), RANK(adv30), 70), 60), 60)
    return LESS(a, b)  # минимум сглаженного ценового условия и корреляции low/adv
