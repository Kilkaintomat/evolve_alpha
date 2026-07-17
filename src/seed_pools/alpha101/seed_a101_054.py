"""Alpha#54 (Kakushadze 2016): ((-1 * ((low - close) * (open^5))) / ((low - high) * (close^5))).

Data: open, close, high, low.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd



def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    num = -1.0 * ((lo - c) * (o ** 5))
    den = (lo - h) * (c ** 5)
    return num / den.replace(0.0, np.nan)  # степенное отношение положения close/open в диапазоне
