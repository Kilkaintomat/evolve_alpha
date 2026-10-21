"""Seed #37 (M. Overnight): overnight-return reversal (Berkman-Koch-Tuttle-Zhang 2012).

Overnight strength concentrates retail attention buying at the open and gives back in
subsequent sessions: cumulated overnight returns predict negatively. The short-horizon cousin
of #36 built from the overnight leg alone. Long weak-overnight names. Fast decay.
Data: open, close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")      # цены открытия
    c = panel["close"].unstack("secid")     # цены закрытия
    overnight = o / SHIFT(c, 1) - 1.0       # ночной гэп каждой бумаги
    month = TS_MEAN(overnight, 21)          # средний ночной ход за месяц (ритейл-хайп)
    return -RANK(month)                     # минус ранг: без ночного перегрева — наверху
