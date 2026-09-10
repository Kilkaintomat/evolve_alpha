"""Alpha#65 (Kakushadze 2016): ((rank(correlation(((open * 0.00817205) + (vwap * (1 - 0.00817205))), sum(adv60, 8.6911), 6.40374)) < rank((open - ts_min(open, 13.635)))) * -1).

Data: open, vwap, value (adv60).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_MIN, TS_SUM, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv60 = TS_MEAN(val, 600)
    mix = o * 0.00817205 + vw * (1 - 0.00817205)
    lhs = RANK(TS_CORR(mix, TS_SUM(adv60, 80), 60))
    rhs = RANK(o - TS_MIN(o, 130))  # floor(13.635)=13
    return (lhs < rhs).astype(float) * -1.0  # минус булев: смесь open/vwap vs позиция open к минимуму
