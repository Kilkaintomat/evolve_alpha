"""Seed #30 (E. Price-volume): Chaikin money flow from close location value.

CLV places the close inside the day's range (+1 at the high, -1 at the low); CMF
volume-weights CLV over a month. Persistent closes near highs on real volume signal
accumulation. Long high CMF. Data: high, low, close, volume.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    hi = panel["high"].unstack("secid")              # максимумы дня
    lo = panel["low"].unstack("secid")               # минимумы дня
    c = panel["close"].unstack("secid")              # закрытия
    vol = panel["volume"].unstack("secid")           # объёмы
    rng = (hi - lo).where((hi - lo) > 0)             # размах дня (ноль-размах в NaN)
    clv = ((c - lo) - (hi - c)) / rng                # положение закрытия в размахе: +1 у хая, -1 у лоя
    cmf = TS_SUM(clv * vol, 21) / TS_SUM(vol, 21)    # объёмно-взвешенное CLV за месяц (money flow)
    return RANK(cmf)                                 # ранг: покупательское давление — наверху
