"""Alpha#42 (Kakushadze 2016): (rank((vwap - close)) / rank((vwap + close))).

Data: close, vwap.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    return RANK(vw - c) / RANK(vw + c)  # контрарианская позиция vwap-close, взвешенная уровнем цены
