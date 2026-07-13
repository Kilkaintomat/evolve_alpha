"""Seed #38 (L. Technical): smoothed Alpha#12 (Kakushadze 2016 / WorldQuant).

sign(delta(volume)) * (-delta(price)): a one-day reversal switched on by the volume-change
direction. The raw daily alpha cannot survive the ТЗ execution (decide t, fill t+1), so the
seed trades its DECAYLINEAR-smoothed 10-day version: persistent volume-confirmed dip-buying
pressure instead of a one-day flicker. Its tradable-horizon IC stays positive (t ~ +3 at
t+2 in the smoke). Data: adj_close, volume.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, SIGN, DELTA, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")           # скорректированные цены
    vol = panel["volume"].unstack("secid")             # объёмы в штуках
    raw = SIGN(DELTA(vol, 1)) * (-DELTA(px, 1) / px.shift(1))  # дневной реверсал, включаемый ростом объёма
    return RANK(DECAYLINEAR(raw, 10))                  # 10-дневное линейно-взвешенное сглаживание и ранг
