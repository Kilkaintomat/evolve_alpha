"""Alpha#68 (Kakushadze 2016): ((Ts_Rank(correlation(rank(high), rank(adv15), 8.91644), 13.9333) < rank(delta(((close * 0.518371) + (low * (1 - 0.518371))), 1.06157))) * -1).

Data: close, high, low, value (adv15).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, DELTA, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv15 = TS_MEAN(val, 150)
    lhs = TS_RANK(TS_CORR(RANK(h), RANK(adv15), 80), 130)  # floor(8.92)=8, floor(13.93)=13
    mix = c * 0.518371 + lo * (1 - 0.518371)
    rhs = RANK(DELTA(mix, 10))  # floor(1.06)=1
    return (lhs < rhs).astype(float) * -1.0  # минус булев: корреляция high/adv vs изменение смеси close/low
