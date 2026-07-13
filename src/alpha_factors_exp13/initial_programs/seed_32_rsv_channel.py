"""Seed #32 (L. Technical): channel position / RSV (Donchian; Qlib Alpha158 RSV).

Where the close sits inside the trailing 20-day high-low channel, in [0, 1]: near the top is
a breakout-style trend signal, the daily-frequency cousin of the 52-week high (#6). Trend
backing: Moskowitz-Ooi-Pedersen 2012. Long high channel position. Medium decay.
Data: high, low, close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX, TS_MIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    hi = panel["high"].unstack("secid")        # максимумы дня
    lo = panel["low"].unstack("secid")         # минимумы дня
    c = panel["close"].unstack("secid")        # закрытия
    top = TS_MAX(hi, 20)                       # верх 20-дневного канала
    bot = TS_MIN(lo, 20)                       # низ канала
    width = (top - bot).where((top - bot) > 0)  # ширина канала (вырожденную в NaN)
    pos = (c - bot) / width                    # позиция закрытия в канале: 0 — у низа, 1 — у верха
    return RANK(pos)                           # ранг: пробойные (у верха канала) — наверху
