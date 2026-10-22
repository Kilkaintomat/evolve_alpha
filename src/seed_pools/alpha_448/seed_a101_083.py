"""Alpha#83 (Kakushadze 2016): ((rank(delay(((high - low) / (sum(close, 5) / 5)), 2)) * rank(rank(volume))) / (((high - low) / (sum(close, 5) / 5)) / (vwap - close))).

Data: close, high, low, volume, vwap.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_SUM, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    hl = (h - lo) / (TS_SUM(c, 5) / 5)  # относительный диапазон
    num = RANK(SHIFT(hl, 2)) * RANK(RANK(v))
    den = hl / (vw - c).replace(0.0, np.nan)  # защита от 0
    return (num / den).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
