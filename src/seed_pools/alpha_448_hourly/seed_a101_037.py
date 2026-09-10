"""Alpha#37 (Kakushadze 2016): (rank(correlation(delay((open - close), 1), close, 200)) + rank((open - close))).

Data: open, close.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, SHIFT, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    return RANK(TS_CORR(SHIFT(o - c, 10), c, 2000)) + RANK(o - c)  # долгая корреляция лаг(open-close) с close плюс ранг гэпа
