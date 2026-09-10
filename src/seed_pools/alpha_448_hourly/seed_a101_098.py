"""Alpha#98 (Kakushadze 2016): (rank(decay_linear(correlation(vwap, sum(adv5, 26.4719), 4.58418), 7.18088)) - rank(decay_linear(Ts_Rank(Ts_ArgMin(correlation(rank(open), rank(adv15), 20.8187), 8.62571), 6.95668), 8.07206))).

Data: open, vwap, value (adv5, adv15).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, TS_RANK, TS_ARGMIN, DECAYLINEAR, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv5 = TS_MEAN(val, 50)
    adv15 = TS_MEAN(val, 150)
    corr4 = vw.rolling(40, min_periods=40).corr(TS_SUM(adv5, 260), pairwise=False)  # 4-дн. корр. (окно<5, инлайн)
    p1 = RANK(DECAYLINEAR(corr4, 70))
    inner = TS_RANK(8 - TS_ARGMIN(TS_CORR(RANK(o), RANK(adv15), 200), 80), 60)  # WorldQuant ts_argmin = индекс минимума от старшего бара
    p2 = RANK(DECAYLINEAR(inner, 80))
    return p1 - p2  # разность сглаженных корреляций vwap/adv и позиции open/adv
