"""Alpha#61 (Kakushadze 2016): (rank((vwap - ts_min(vwap, 16.1219))) < rank(correlation(vwap, adv180, 17.9282))).

Data: vwap, value (adv180).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_MIN, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv180 = TS_MEAN(val, 1800)
    lhs = RANK(vw - TS_MIN(vw, 160))  # окно floor(16.12)=16
    rhs = RANK(TS_CORR(vw, adv180, 170))  # окно floor(17.93)=17
    return (lhs < rhs).astype(float)  # булев: рост vwap над минимумом против связи vwap с оборотом
