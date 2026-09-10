"""Alpha#78 (Kakushadze 2016): (rank(correlation(sum(((low * 0.352233) + (vwap * (1 - 0.352233))), 19.7428), sum(adv40, 19.7428), 6.83313))^rank(correlation(rank(vwap), rank(volume), 5.77492))).

Data: low, volume, vwap, value (adv40).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv40 = TS_MEAN(val, 400)
    mix = lo * 0.352233 + vw * (1 - 0.352233)
    base = RANK(TS_CORR(TS_SUM(mix, 190), TS_SUM(adv40, 190), 60))
    expo = RANK(TS_CORR(RANK(vw), RANK(v), 50))
    return base ** expo  # степенная комбинация корреляций смеси low/vwap и vwap/volume
