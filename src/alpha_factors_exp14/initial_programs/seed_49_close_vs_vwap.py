"""Seed #49 (E. Price-volume): closing pressure versus VWAP.

Closes persistently above the day's volume-weighted average price mean buyers dominated the
tape into the close (institutional accumulation footprint); order-flow persistence carries it
forward. Uses the vwap column no other seed touches; kin of WQ Alpha#41. Long high closing
pressure. Fast-medium decay. Data: close, vwap.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")        # цены закрытия
    vw = panel["vwap"].unstack("secid")        # средневзвешенные цены дня
    press = c / vw.where(vw > 0) - 1.0         # закрытие выше VWAP — покупатели давили в конец дня
    return RANK(TS_MEAN(press, 10))            # 10-дневное среднее и ранг: устойчивое давление — наверху
