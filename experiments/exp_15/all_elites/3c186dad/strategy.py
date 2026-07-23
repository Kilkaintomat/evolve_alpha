from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking metrics for cross-sectional computation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid').abs()
    val = panel['value'].unstack('secid')
    
    # Liquidity-adjusted pressure score using Amihud-like ratio.
    # We measure normalized divergence from VWAP, scaled by turnover inverse.
    # This filters out noise in low-liquidity, high-volatility regimes.
    pressure = (c - vwap) / (vwap + 1e-12)
    amihud = ret / (val + 1e-12)
    
    # Combine pressure with liquidity-adjustment to focus on high-conviction moves.
    # We use rank-normalization to maintain stability across regimes.
    signal = RANK(pressure) * (1.0 / (amihud.rolling(20).mean() + 1e-12))
    
    # Increase smoothing horizon to 120 days to ensure signal is 'slow and smooth',
    # targeting a significant reduction in signal turnover as per performance insights.
    factor = DECAYLINEAR(signal, 120)
    
    # Return the factor, normalized by rank to keep the signal cross-sectionally stable.
    # Negative alignment is used to capture the mean-reversion characteristic of VWAP divergence.
    return -RANK(factor)