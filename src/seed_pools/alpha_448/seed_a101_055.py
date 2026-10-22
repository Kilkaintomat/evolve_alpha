"""Alpha#55 (Kakushadze 2016): (-1 * correlation(rank(((close - ts_min(low, 12)) / (ts_max(high, 12) - ts_min(low, 12)))), rank(volume), 6)).

Data: close, high, low, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_MAX, TS_MIN, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    rng = (TS_MAX(h, 12) - TS_MIN(lo, 12)).replace(0.0, np.nan)  # 12-дн. диапазон (защита от 0)
    pos = (c - TS_MIN(lo, 12)) / rng
    return (-1.0 * TS_CORR(RANK(pos), RANK(v), 6)).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
