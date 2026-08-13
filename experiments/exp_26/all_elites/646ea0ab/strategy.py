from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract close prices and turnovers to construct a liquid-impact metric
    c = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    # Calculate daily returns
    ret = (c / SHIFT(c, 1)) - 1.0
    # Amihud-style impact: return magnitude per unit of turnover
    # We want to measure the price response to trading activity
    impact = ret.abs() / (turnover + 1e-9)
    # Normalizing via ZSCORE ensures the factor is cross-sectionally robust
    # We rank the impact: high impact per turnover often signals fragility or institutional liquidity demand
    # By negative ranking, we penalize stocks with disproportionate price moves on low turnover
    signal = -ZSCORE(impact)
    return signal