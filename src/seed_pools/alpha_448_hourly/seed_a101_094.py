"""Alpha#94 (Kakushadze 2016): ((rank((vwap - ts_min(vwap, 11.5783)))^Ts_Rank(correlation(Ts_Rank(vwap, 19.6462), Ts_Rank(adv60, 4.02992), 18.0926), 2.70756)) * -1).

Data: vwap, value (adv60).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_MIN, TS_RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv60 = TS_MEAN(val, 600)
    base = RANK(vw - TS_MIN(vw, 110))  # floor(11.58)=11
    expo = TS_RANK(TS_CORR(TS_RANK(vw, 190), TS_RANK(adv60, 40), 180), 20)
    return (base ** expo) * -1.0  # минус степенная позиция vwap над минимумом с корреляционным показателем
