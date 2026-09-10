"""Alpha#20 (Kakushadze 2016): (((-1 * rank((open - delay(high, 1)))) * rank((open - delay(close, 1)))) * rank((open - delay(low, 1)))).

Data: open, close, high, low.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    return (-1.0 * RANK(o - SHIFT(h, 10))) * RANK(o - SHIFT(c, 10)) * RANK(o - SHIFT(lo, 10))  # гэп открытия против вчерашних high/close/low
