"""Alpha#41 (Kakushadze 2016): (((high * low)^0.5) - vwap).

Data: high, low, vwap.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd



def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    return (h * lo) ** 0.5 - vw  # отклонение геометрической средней диапазона от vwap
