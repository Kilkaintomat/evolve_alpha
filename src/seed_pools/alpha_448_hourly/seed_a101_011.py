"""Alpha#11 (Kakushadze 2016): ((rank(ts_max((vwap - close), 3)) + rank(ts_min((vwap - close), 3))) * rank(delta(volume, 3))).

Data: close, volume, vwap.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX, TS_MIN, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    x = vw - c  # спред vwap-close
    return (RANK(TS_MAX(x, 30)) + RANK(TS_MIN(x, 30))) * RANK(DELTA(v, 30))  # диапазон спреда vwap-close, взвешенный изменением объёма
