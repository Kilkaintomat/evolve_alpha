"""Alpha#50 (Kakushadze 2016): (-1 * ts_max(rank(correlation(rank(volume), rank(vwap), 5)), 5)).

Data: volume, vwap.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    return -1.0 * TS_MAX(RANK(TS_CORR(RANK(v), RANK(vw), 50)), 50)  # минус 5-дн. максимум ранга корреляции объёма и vwap
