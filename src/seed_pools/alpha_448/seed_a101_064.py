"""Alpha#64 (Kakushadze 2016): ((rank(correlation(sum(((open * 0.178404) + (low * (1 - 0.178404))), 12.7054), sum(adv120, 12.7054), 16.6208)) < rank(delta(((((high + low) / 2) * 0.178404) + (vwap * (1 - 0.178404))), 3.69741))) * -1).

Data: open, high, low, vwap, value (adv120).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, DELTA, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv120 = TS_MEAN(val, 120)
    mix1 = o * 0.178404 + lo * (1 - 0.178404)
    lhs = RANK(TS_CORR(TS_SUM(mix1, 12), TS_SUM(adv120, 12), 16))  # окна floor
    mix2 = ((h + lo) / 2) * 0.178404 + vw * (1 - 0.178404)
    rhs = RANK(DELTA(mix2, 3))  # floor(3.697)=3
    return (lhs < rhs).astype(float) * -1.0  # минус булев по корреляции смеси цен с оборотом
