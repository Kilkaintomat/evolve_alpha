"""Alpha#60 (Kakushadze 2016): (0 - (1 * ((2 * scale(rank(((((close - low) - (high - close)) / (high - low)) * volume)))) - scale(rank(ts_argmax(close, 10)))))).

Data: close, high, low, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, SCALE, TS_ARGMAX


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    rng = (h - lo).replace(0.0, np.nan)  # дневной диапазон (защита от 0)
    x = (((c - lo) - (h - c)) / rng) * v
    part = 2.0 * SCALE(RANK(x)) - SCALE(RANK(10 - TS_ARGMAX(c, 100)))  # WorldQuant ts_argmax = индекс 10-дн. максимума от старшего бара
    return 0.0 - part  # минус баланс денежного потока против свежести 10-дн. максимума
