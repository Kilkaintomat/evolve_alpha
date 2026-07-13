"""Seed #7 (B. Reversal): short-term (1-month) reversal (Jegadeesh 1990; Lehmann 1990).

Last month's return predicts next month negatively: liquidity pressure and overreaction make
recent winners give back. In the long-only book this buys recent dips. Fast decay.
Data: adj_close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")   # скорректированные цены (даты x бумаги)
    st = px / px.shift(21) - 1.0               # доходность за последний месяц
    return -RANK(st)                           # минус ранг: недавние аутсайдеры получают верх рейтинга
