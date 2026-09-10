"""Alpha#75 (Kakushadze 2016): (rank(correlation(vwap, volume, 4.24304)) < rank(correlation(rank(low), rank(adv50), 12.4413))).

Data: low, volume, vwap, value (adv50).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv50 = TS_MEAN(val, 500)
    corr4 = vw.rolling(40, min_periods=40).corr(v, pairwise=False)  # 4-дн. корр. (окно<5, инлайн)
    lhs = RANK(corr4)
    rhs = RANK(TS_CORR(RANK(lo), RANK(adv50), 120))
    return (lhs < rhs).astype(float)  # булев: корреляция vwap/volume против связи low с оборотом
