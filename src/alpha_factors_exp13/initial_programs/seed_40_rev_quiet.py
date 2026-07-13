"""Seed #40 (B. Reversal): volume-conditioned quiet reversal (Lee-Swaminathan 2000).

The 1-month reversal is strong among LOW-turnover names (neglected dips bounce back), while
high-turnover losers keep falling. The interaction buys quiet dips only: the turnover rank
scales the reversal bet toward neglected names. Fast decay. Data: adj_close, turnover.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")       # скорректированные цены
    turn = panel["turnover"].unstack("secid")      # оборачиваемость
    st = px / px.shift(21) - 1.0                   # доходность за последний месяц
    quiet = 1.0 - RANK(TS_MEAN(turn, 21))          # «тихость»: 1 — самый неторгуемый, 0 — самый активный
    return (0.5 - RANK(st)) * quiet                # центрированный реверсал, усиленный у тихих бумаг
