"""Alpha#52 (Kakushadze 2016): ((((-1 * ts_min(low, 5)) + delay(ts_min(low, 5), 5)) * rank(((sum(returns, 240) - sum(returns, 20)) / 220))) * ts_rank(volume, 5)).

Data: close, low, volume (returns).
Source: arXiv:1601.00991 Appendix A. returns = close.pct_change().
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MIN, TS_SUM, TS_RANK, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
    tmin = TS_MIN(lo, 50)  # 5-дн. минимум low
    p1 = (-1.0 * tmin) + SHIFT(tmin, 50)
    p2 = RANK((TS_SUM(r, 2400) - TS_SUM(r, 200)) / 220)
    return p1 * p2 * TS_RANK(v, 50)  # сдвиг 5-дн. минимума × среднесрочная доходность × всплеск объёма
