"""Alpha#19 (Kakushadze 2016): ((-1 * sign(((close - delay(close, 7)) + delta(close, 7)))) * (1 + rank((1 + sum(returns, 250))))).

Data: close (returns).
Source: arXiv:1601.00991 Appendix A. returns = close.pct_change().
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM, DELTA, SHIFT, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
    s = SIGN((c - SHIFT(c, 70)) + DELTA(c, 70))  # знак 7-дн. импульса
    return (-1.0 * s) * (1.0 + RANK(1.0 + TS_SUM(r, 2500)))  # знак 7-дн. импульса × ранг годовой доходности
