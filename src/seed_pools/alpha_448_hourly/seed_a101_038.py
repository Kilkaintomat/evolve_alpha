"""Alpha#38 (Kakushadze 2016): ((-1 * rank(Ts_Rank(close, 10))) * rank((close / open))).

Data: open, close.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    return (-1.0 * RANK(TS_RANK(c, 100))) * RANK(c / o)  # минус позиция close за 10 дней × ранг внутридневного роста
