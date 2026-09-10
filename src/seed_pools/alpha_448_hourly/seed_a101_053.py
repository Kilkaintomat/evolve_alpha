"""Alpha#53 (Kakushadze 2016): (-1 * delta((((close - low) - (high - close)) / (close - low)), 9)).

Data: close, high, low.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    x = ((c - lo) - (h - c)) / (c - lo).replace(0.0, np.nan)  # позиция close в диапазоне (защита от 0)
    return -1.0 * DELTA(x, 90)  # минус 9-дн. изменение позиции close в дневном диапазоне
