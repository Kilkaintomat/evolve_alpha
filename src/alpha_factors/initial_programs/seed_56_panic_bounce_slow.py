"""Seed #56 (B. Reversal): SLOW panic bounce, liquidity provision (smoothed #41).

Same mechanism as seed #41 (Nagel 2012: heavy-volume selloffs mark forced selling that
bounces), but the raw weekly interaction reshuffles the ranking daily (~170x/yr turnover)
and dies on the t+1 fill. Here the crash-with-volume signal is DECAYLINEAR-accumulated so
the book rides the multi-day recovery, not the one-day flip. Data: adj_close, volume.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")       # скорректированные цены
    vol = panel["volume"].unstack("secid")         # объёмы
    r5 = px / px.shift(5) - 1.0                    # ход за последнюю неделю
    spike = TS_MEAN(vol, 5) / TS_MEAN(vol, 60)     # всплеск объёма: неделя к кварталу
    panic = (0.5 - RANK(r5)) * RANK(spike)         # падение на объёме = вынужденные продажи
    return RANK(DECAYLINEAR(panic, 10))            # двухнедельное накопление: откуп длится дни, не день
