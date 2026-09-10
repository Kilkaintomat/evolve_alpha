"""Alpha#29 (Kakushadze 2016): (min(product(rank(rank(scale(log(sum(ts_min(rank(rank((-1 * rank(delta((close - 1), 5))))), 2), 1))))), 1), 5) + ts_rank(delay((-1 * returns), 6), 5)).

Data: close (returns).
Source: arXiv:1601.00991 Appendix A. returns = close.pct_change().
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, SCALE, TS_MIN, TS_RANK, DELTA, SHIFT, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
    base = RANK(RANK(-1.0 * RANK(DELTA(c - 1.0, 50))))  # вложенные ранги 5-дн. изменения (close-1)
    tmin = TS_MIN(base, 20)  # 2-дн. временной минимум рангов
    scaled = RANK(RANK(SCALE(LOG(tmin))))  # log->scale->rank->rank (sum/·1 и product/·1 = тождество)
    left = TS_MIN(scaled, 50)  # min(...,5): 5-дн. временной минимум
    return left + TS_RANK(SHIFT(-1.0 * r, 60), 50)  # вложенный реверсал плюс ts_rank задержанной обратной доходности
