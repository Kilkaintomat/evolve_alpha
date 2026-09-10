"""Alpha#25 (Kakushadze 2016): rank(((((-1 * returns) * adv20) * vwap) * (high - close))).

Data: close, high, vwap, value (adv20).
Source: arXiv:1601.00991 Appendix A. returns = close.pct_change(). adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
    adv20 = TS_MEAN(val, 200)  # средний оборот
    return RANK(((-1.0 * r) * adv20 * vw) * (h - c))  # ранг взвешенного оборотом реверсала к вершине дня
