"""Alpha#24 (Kakushadze 2016): ((((delta((sum(close, 100) / 100), 100) / delay(close, 100)) < 0.05) || ((delta((sum(close, 100) / 100), 100) / delay(close, 100)) == 0.05)) ? (-1 * (close - ts_min(close, 100))) : (-1 * delta(close, 3))).

Data: close.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_MIN, TS_SUM, DELTA, SHIFT


def _ite(cond, a, b):
    """Elementwise ternary cond ? a : b over aligned (begin x secid) frames."""
    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b),
                        index=cond.index, columns=cond.columns)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    ma100 = TS_SUM(c, 1000) / 100  # 100-дн. среднее close
    metric = DELTA(ma100, 1000) / SHIFT(c, 1000)  # нормированный 100-дн. дрейф среднего
    cond = (metric < 0.05) | (metric == 0.05)
    return _ite(cond, -1.0 * (c - TS_MIN(c, 1000)), -1.0 * DELTA(c, 30))  # смена режима: реверсал к 100-дн. минимуму или короткий реверсал
