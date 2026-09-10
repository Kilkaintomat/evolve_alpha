"""Alpha#73 (Kakushadze 2016): (max(rank(decay_linear(delta(vwap, 4.72775), 2.91864)), Ts_Rank(decay_linear(((delta(((open * 0.147155) + (low * (1 - 0.147155))), 2.03608) / ((open * 0.147155) + (low * (1 - 0.147155)))) * -1), 3.33829), 16.7411)) * -1).

Data: open, low, vwap.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_RANK, DELTA, DECAYLINEAR
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    mix = o * 0.147155 + lo * (1 - 0.147155)
    a = RANK(DECAYLINEAR(DELTA(vw, 40), 20))  # floor(4.73)=4, floor(2.92)=2
    inner = (DELTA(mix, 20) / mix) * -1.0  # floor(2.04)=2
    b = TS_RANK(DECAYLINEAR(inner, 30), 160)  # floor(3.34)=3, floor(16.74)=16
    return GREATER(a, b) * -1.0  # минус максимум сглаженного изменения vwap и относительного изменения смеси
