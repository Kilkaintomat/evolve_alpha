"""Alpha#57 (Kakushadze 2016): (0 - (1 * ((close - vwap) / decay_linear(rank(ts_argmax(close, 30)), 2)))).

Data: close, vwap.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_ARGMAX, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    dl = DECAYLINEAR(RANK(30 - TS_ARGMAX(c, 300)), 20).replace(0.0, np.nan)  # WorldQuant ts_argmax = индекс 30-дн. максимума от старшего бара (защита от 0)
    return 0.0 - ((c - vw) / dl)  # минус отклонение close от vwap, нормированное свежестью максимума
