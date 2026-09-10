"""Alpha#71 (Kakushadze 2016): max(Ts_Rank(decay_linear(correlation(Ts_Rank(close, 3.43976), Ts_Rank(adv180, 12.0647), 18.0175), 4.20501), 15.6948), Ts_Rank(decay_linear((rank(((low + open) - (vwap + vwap)))^2), 16.4662), 4.4388)).

Data: open, close, low, vwap, value (adv180).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, DECAYLINEAR, TS_CORR
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv180 = TS_MEAN(val, 1800)
    a = TS_RANK(DECAYLINEAR(TS_CORR(TS_RANK(c, 30), TS_RANK(adv180, 120), 180), 40), 150)
    b = TS_RANK(DECAYLINEAR(RANK((lo + o) - (vw + vw)) ** 2, 160), 40)
    return GREATER(a, b)  # максимум сглаженных сигналов (корреляция close/adv и позиция low+open)
