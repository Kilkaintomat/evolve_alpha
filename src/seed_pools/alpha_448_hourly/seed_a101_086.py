"""Alpha#86 (Kakushadze 2016): ((Ts_Rank(correlation(close, sum(adv20, 14.7444), 6.00049), 20.4195) < rank(((open + close) - (vwap + open)))) * -1).

Data: open, close, vwap, value (adv20).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, TS_RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv20 = TS_MEAN(val, 200)
    lhs = TS_RANK(TS_CORR(c, TS_SUM(adv20, 140), 60), 200)  # окна floor
    rhs = RANK((o + c) - (vw + o))
    return (lhs < rhs).astype(float) * -1.0  # минус булев: корреляция close/adv vs (close-vwap)
