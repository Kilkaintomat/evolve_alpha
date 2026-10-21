"""Alpha#101 (Kakushadze 2016): ((close - open) / ((high - low) + .001)).

Data: open, close, high, low.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd



def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    return (c - o) / ((h - lo) + 0.001)  # внутридневное давление close-open к диапазону
