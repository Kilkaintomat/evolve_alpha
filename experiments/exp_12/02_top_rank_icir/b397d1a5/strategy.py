"""Multi-horizon volume-weighted sign consistency momentum (synthesized from Seeds #50 & #52).

Measures the consistency of daily sign direction scaled by volume conviction across three slow
horizons (quarterly, semi-annual, annual). The output is smoothed with a slow EMA to minimize
transaction costs and maximize RankICIR fitness.
"""
from __future__ import annotations

import pandas as pd

from helper import EMA, RANK, SIGN, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary series to wide frames (begin x secid)
    ret = panel["ret"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    
    # Calculate volume surge: current volume relative to its 126-bar average
    # This weights return signs by institutional participation strength
    vol_ma = TS_MEAN(volume, 126)
    vol_weight = volume / (vol_ma + 1e-8)
    weighted_sign = SIGN(ret) * vol_weight
    
    # Multi-horizon aggregation over slow, cost-effective windows
    # Horizons chosen to capture quarterly (63), semi-annual (126), and annual (252) trends
    blend = None
    for lag in (63, 126, 252):
        sig = TS_MEAN(weighted_sign, lag)
        blend = sig if blend is None else blend + sig
    
    # Average the signals from all horizons to capture trend agreement
    avg_signal = blend / 3.0
    
    # Smooth the final score before ranking to suppress daily noise and minimize turnover
    smoothed_signal = EMA(avg_signal, 21)
    
    # Rank the smoothed signal: stable, high-conviction trends go to the top
    return RANK(smoothed_signal)