"""Alpha#46 (Kakushadze 2016): ((0.25 < (((delay(close, 20) - delay(close, 10)) / 10) - ((delay(close, 10) - close) / 10))) ? (-1 * 1) : (((((delay(close, 20) - delay(close, 10)) / 10) - ((delay(close, 10) - close) / 10)) < 0) ? 1 : ((-1 * 1) * (close - delay(close, 1))))).

Data: close.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import SHIFT


def _ite(cond, a, b):
    """Elementwise ternary cond ? a : b over aligned (begin x secid) frames."""
    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b),
                        index=cond.index, columns=cond.columns)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    metric = (SHIFT(c, 200) - SHIFT(c, 100)) / 10 - (SHIFT(c, 100) - c) / 10  # кривизна 20/10-дн. тренда
    inner = _ite(metric < 0, 1.0, -1.0 * (c - SHIFT(c, 10)))
    return _ite(0.25 < metric, -1.0, inner)  # сигнал по кривизне 20/10-дн. тренда
