"""Alpha#18 (Kakushadze 2016): (-1 * rank(((stddev(abs((close - open)), 5) + (close - open)) + correlation(close, open, 10)))).

Data: open, close.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_STD, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    diff = c - o  # тело свечи
    return -1.0 * RANK(TS_STD(np.abs(diff), 50) + diff + TS_CORR(c, o, 100))  # минус ранг волатильности тела свечи и корреляции close/open
