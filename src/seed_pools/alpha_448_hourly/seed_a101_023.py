"""Alpha#23 (Kakushadze 2016): (((sum(high, 20) / 20) < high) ? (-1 * delta(high, 2)) : 0).

Data: high.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_SUM, DELTA


def _ite(cond, a, b):
    """Elementwise ternary cond ? a : b over aligned (begin x secid) frames."""
    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b),
                        index=cond.index, columns=cond.columns)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    cond = (TS_SUM(h, 200) / 20) < h  # high выше 20-дн. среднего
    return _ite(cond, -1.0 * DELTA(h, 20), 0.0)  # реверсал high при пробое 20-дн. среднего, иначе 0
