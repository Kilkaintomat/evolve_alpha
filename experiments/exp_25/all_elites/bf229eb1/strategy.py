from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Intraday mean-reversion: Price divergence from VWAP
    # Captures transient liquidity exhaustion effects
    vwap_pressure = (c - vwap) / (c + 1e-9)

    # 2. Overnight gap reversal: Captures market inefficiency at open
    # Close-to-Open gap often reflects overnight news processing noise
    gap_reversal = -1.0 * (o / c.shift(1) - 1.0)

    # 3. Volume-liquidity conviction: Using turnover ratio as a proxy for participation
    # Scaling pressure by participation ensures conviction in the signal
    conviction = turn_scale = TS_MEAN(turnover, 20)

    # 4. Signed Volume-Return Correlation: Measures directional pressure
    # Differentiates between bullish/bearish exhaustion
    vol_ret_corr = TS_CORR(ret, v, 10)

    # 5. Composite signal construction
    # Combining reversal components with liquidity conviction
    raw_signal = (vwap_pressure + 0.5 * gap_reversal) * conviction * vol_ret_corr

    # 6. Temporal smoothing: 20-day EMA to balance responsiveness vs turnover
    # Reducing window from 60 to 20 to improve RankIC and alpha decay
    smoothed_alpha = EMA(raw_signal, 20)

    # 7. Final cross-sectional ranking
    # Forces boundedness and relative ordering for the long-only book
    return RANK(smoothed_alpha)