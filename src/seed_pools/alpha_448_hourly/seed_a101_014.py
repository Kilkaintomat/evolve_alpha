"""Alpha#14 (Kakushadze 2016): ((-1 * rank(delta(returns, 3))) * correlation(open, volume, 10)).

Data: open, close (returns), volume.
Source: arXiv:1601.00991 Appendix A. returns = close.pct_change().
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
    return (-1.0 * RANK(DELTA(r, 30))) * TS_CORR(o, v, 100)  # изменение доходности × корреляция открытия и объёма
