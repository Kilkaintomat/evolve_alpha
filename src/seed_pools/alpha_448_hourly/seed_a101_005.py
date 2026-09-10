"""Alpha#5 (Kakushadze 2016): (rank((open - (sum(vwap, 10) / 10))) * (-1 * abs(rank((close - vwap))))).

Data: open, close, vwap.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    p1 = RANK(o - TS_SUM(vw, 100) / 10)  # ранг отклонения открытия от 10-дн. среднего vwap
    p2 = -1.0 * np.abs(RANK(c - vw))  # минус модуль ранга (close-vwap)
    return p1 * p2  # давление открытия против vwap и позиция close к vwap
