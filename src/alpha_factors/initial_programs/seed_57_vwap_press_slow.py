"""Seed #57 (E. Price-volume): SLOW closing pressure versus VWAP (smoothed #49).

Same accumulation-footprint mechanism as seed #49 (closes above VWAP = buyers pressed into
the close), but the 10-day mean still reshuffles daily (~120x/yr). Here the footprint is
measured over a quarter with linear decay: only names where buyers dominated the tape for
WEEKS rank high — the institutional-accumulation reading, not the daily jitter.
Data: close, vwap.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")        # цены закрытия
    vw = panel["vwap"].unstack("secid")        # средневзвешенные цены дня
    press = c / vw.where(vw > 0) - 1.0         # закрытие выше VWAP: покупатели давили в конец дня
    return RANK(DECAYLINEAR(press, 63))        # квартальный след накопления с линейным затуханием
