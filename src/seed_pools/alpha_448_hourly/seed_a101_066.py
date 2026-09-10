"""Alpha#66 (Kakushadze 2016): ((rank(decay_linear(delta(vwap, 3.51013), 7.23052)) + Ts_Rank(decay_linear(((((low * 0.96633) + (low * (1 - 0.96633))) - vwap) / (open - ((high + low) / 2))), 11.4157), 6.72611)) * -1).

Data: open, high, low, vwap.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_RANK, DELTA, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    p1 = RANK(DECAYLINEAR(DELTA(vw, 30), 70))  # floor(3.51)=3, floor(7.23)=7
    den = (o - (h + lo) / 2).replace(0.0, np.nan)  # защита от 0
    inner = (lo - vw) / den  # (low*0.966+low*0.034)=low
    p2 = TS_RANK(DECAYLINEAR(inner, 110), 60)  # floor(11.42)=11, floor(6.73)=6
    return (p1 + p2) * -1.0  # минус сумма сглаженного изменения vwap и позиции low к середине диапазона
