"""Seed #29 (E. Price-volume): on-balance-volume slope (Granville 1963).

OBV accumulates volume on up days and subtracts it on down days; a rising OBV signals
accumulation even when price is flat. Practitioner heuristic kept as a cheap directional
volume-flow axis with low correlation to price momentum. Long rising OBV.
Data: adj_close, volume. cumsum is trailing (past-only), so the factor stays causal.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, SIGN, DELTA, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")             # скорректированные цены
    vol = panel["volume"].unstack("secid")               # объёмы в штуках
    obv = (SIGN(DELTA(px, 1)) * vol).cumsum()            # OBV: объём со знаком дневного хода, накопительно (NaN у неторгуемых имён — point-in-time)
    slope = DELTA(obv, 21) / (21.0 * TS_MEAN(vol, 63))   # месячный наклон OBV, нормированный средним объёмом
    return RANK(slope)                                   # ранг: устойчивый приток объёма в рост — наверху
