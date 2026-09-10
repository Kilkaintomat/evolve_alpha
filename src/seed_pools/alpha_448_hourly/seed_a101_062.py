"""Alpha#62 (Kakushadze 2016): ((rank(correlation(vwap, sum(adv20, 22.4101), 9.91009)) < rank(((rank(open) + rank(open)) < (rank(((high + low) / 2)) + rank(high))))) * -1).

Data: open, high, low, vwap, value (adv20).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv20 = TS_MEAN(val, 200)
    inner = ((RANK(o) + RANK(o)) < (RANK((h + lo) / 2) + RANK(h))).astype(float)
    lhs = RANK(TS_CORR(vw, TS_SUM(adv20, 220), 90))  # окна floor(22.41)=22, floor(9.91)=9
    return (lhs < RANK(inner)).astype(float) * -1.0  # минус булев по корреляции vwap/adv и структуре открытия
