"""Alpha#9 (Kakushadze 2016): ((0 < ts_min(delta(close, 1), 5)) ? delta(close, 1) : ((ts_max(delta(close, 1), 5) < 0) ? delta(close, 1) : (-1 * delta(close, 1)))).

Data: close.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_MAX, TS_MIN, DELTA


def _ite(cond, a, b):
    """Elementwise ternary cond ? a : b over aligned (begin x secid) frames."""
    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b),
                        index=cond.index, columns=cond.columns)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    d1 = DELTA(c, 10)  # дневное изменение close
    inner = _ite(TS_MAX(d1, 50) < 0, d1, -1.0 * d1)  # тренд при 5-дн. max<0, иначе реверсал
    return _ite(0 < TS_MIN(d1, 50), d1, inner)  # условный momentum/реверсал по знаку 5-дн. экстремумов изменения
