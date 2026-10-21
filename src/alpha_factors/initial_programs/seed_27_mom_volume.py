"""Seed #27 (A. Momentum): volume-conditioned momentum (Lee-Swaminathan 2000).

Momentum is stronger among high-turnover names (2-7%/yr over plain momentum);
Teplova-Tomtosov report the same composite stabilizes momentum on Russian data. Interaction:
turnover rank scales the SIZE of the momentum bet, not its side. Data: adj_close, turnover.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")     # скорректированные цены
    turn = panel["turnover"].unstack("secid")    # оборачиваемость (объём к числу акций)
    mom = px.shift(21) / px.shift(252) - 1.0     # импульс 12-1
    amp = RANK(TS_MEAN(turn, 252))               # ранг годовой оборачиваемости: множитель силы сигнала
    return (RANK(mom) - 0.5) * amp               # центрированный импульс, усиленный торговой активностью
