"""Alpha#8 (Kakushadze 2016): (-1 * rank(((sum(open, 5) * sum(returns, 5)) - delay((sum(open, 5) * sum(returns, 5)), 10)))).

Data: open, close (returns).
Source: arXiv:1601.00991 Appendix A. returns = close.pct_change().
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
    s = TS_SUM(o, 50) * TS_SUM(r, 50)  # произведение 5-дн. сумм открытия и доходности
    return -1.0 * RANK(s - SHIFT(s, 100))  # минус ранг 10-дн. изменения импульса
