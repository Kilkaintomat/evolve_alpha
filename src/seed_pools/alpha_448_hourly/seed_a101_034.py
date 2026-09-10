"""Alpha#34 (Kakushadze 2016): rank(((1 - rank((stddev(returns, 2) / stddev(returns, 5)))) + (1 - rank(delta(close, 1))))).

Data: close (returns).
Source: arXiv:1601.00991 Appendix A. returns = close.pct_change().
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_STD, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
    ratio = TS_STD(r, 20) / TS_STD(r, 50).replace(0.0, np.nan)  # коротко/долгая волатильность
    return RANK((1.0 - RANK(ratio)) + (1.0 - RANK(DELTA(c, 10))))  # ранг сочетания стабильности волатильности и реверсала
