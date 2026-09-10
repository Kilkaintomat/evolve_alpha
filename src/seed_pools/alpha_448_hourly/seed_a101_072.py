"""Alpha#72 (Kakushadze 2016): (rank(decay_linear(correlation(((high + low) / 2), adv40, 8.93345), 10.1519)) / rank(decay_linear(correlation(Ts_Rank(vwap, 3.72469), Ts_Rank(volume, 18.5188), 6.86671), 2.95011))).

Data: high, low, volume, vwap, value (adv40).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, DECAYLINEAR, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv40 = TS_MEAN(val, 400)
    num = RANK(DECAYLINEAR(TS_CORR((h + lo) / 2, adv40, 80), 100))
    den = RANK(DECAYLINEAR(TS_CORR(TS_RANK(vw, 30), TS_RANK(v, 180), 60), 20))
    return num / den  # отношение сглаженных корреляций середины диапазона и vwap с объёмом
