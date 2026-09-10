"""Alpha#35 (Kakushadze 2016): ((Ts_Rank(volume, 32) * (1 - Ts_Rank(((close + high) - low), 16))) * (1 - Ts_Rank(returns, 32))).

Data: close, high, low, volume (returns).
Source: arXiv:1601.00991 Appendix A. returns = close.pct_change().
"""
from __future__ import annotations

import pandas as pd

from helper import TS_RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
    return (TS_RANK(v, 320) * (1.0 - TS_RANK((c + h) - lo, 160))) * (1.0 - TS_RANK(r, 320))  # всплеск объёма при низком ценовом уровне и доходности
