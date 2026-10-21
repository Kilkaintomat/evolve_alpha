"""Alpha#56 (Kakushadze 2016): (0 - (1 * (rank((sum(returns, 10) / sum(sum(returns, 2), 3))) * rank((returns * cap))))).

Data: close, cap. cap = close * as-of shares outstanding (panel column 'cap').
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    cap = panel["cap"].unstack("secid")
    r = c.pct_change(fill_method=None)
    t1 = RANK(TS_SUM(r, 10) / TS_SUM(TS_SUM(r, 2), 3))
    t2 = RANK(r * cap)
    return -1.0 * (t1 * t2)
