"""Seed #41 (B. Reversal): panic bounce, liquidity provision (Nagel 2012).

Short-horizon reversal is compensation for providing liquidity, and it is strongest after
heavy-volume selloffs: a 5-day drop on a volume spike marks forced selling that bounces. The
interaction buys crash days WITH volume confirmation, unlike the calendar reversal of #7.
Very fast decay. Data: adj_close, volume.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")       # скорректированные цены
    vol = panel["volume"].unstack("secid")         # объёмы
    r5 = px / px.shift(5) - 1.0                    # ход за последнюю неделю
    spike = TS_MEAN(vol, 5) / TS_MEAN(vol, 60)     # всплеск объёма: неделя к кварталу
    return (0.5 - RANK(r5)) * RANK(spike)          # недельные падения на объёме — наверх (ставка на откуп)
