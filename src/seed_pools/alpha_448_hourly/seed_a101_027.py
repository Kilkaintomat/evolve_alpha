"""Alpha#27 (Kakushadze 2016): ((0.5 < rank((sum(correlation(rank(volume), rank(vwap), 6), 2) / 2.0))) ? (-1 * 1) : 1).

Data: volume, vwap.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_SUM, TS_CORR


def _ite(cond, a, b):
    """Elementwise ternary cond ? a : b over aligned (begin x secid) frames."""
    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b),
                        index=cond.index, columns=cond.columns)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    metric = RANK(TS_SUM(TS_CORR(RANK(v), RANK(vw), 60), 20) / 2.0)  # сглаженная корреляция объём/vwap
    return _ite(0.5 < metric, -1.0, 1.0)  # знак сигнала по силе корреляции объёма и vwap
