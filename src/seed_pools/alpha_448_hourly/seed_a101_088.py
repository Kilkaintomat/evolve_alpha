"""Alpha#88 (Kakushadze 2016): min(rank(decay_linear(((rank(open) + rank(low)) - (rank(high) + rank(close))), 8.06882)), Ts_Rank(decay_linear(correlation(Ts_Rank(close, 8.44728), Ts_Rank(adv60, 20.6966), 8.01266), 6.65053), 2.61957)).

Data: open, close, high, low, value (adv60).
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
    adv60 = TS_MEAN(val, 600)
    a = RANK(DECAYLINEAR((RANK(o) + RANK(lo)) - (RANK(h) + RANK(c)), 80))
    b = TS_RANK(DECAYLINEAR(TS_CORR(TS_RANK(c, 80), TS_RANK(adv60, 200), 80), 60), 20)
    return LESS(a, b)  # минимум сглаженной структуры OHLC-рангов и корреляции close/adv
