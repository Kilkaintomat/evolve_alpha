from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price series for cross-sectional processing
    # Using adj_close to maintain consistency across historical splits
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # Calculate Parkinson range volatility (high/low ratios) as a proxy for 
    # intraday volatility, which helps weight the signal against volatile conditions
    volatility = (np.log(h / l)**2).rolling(20).mean()

    # Calculate a simple trend signal as the 20-day return
    # This captures the directionality observed in MOEX structural trends
    returns = c.pct_change(20)

    # Normalize the return trend by the volatility proxy to adjust for 
    # risk-adjusted momentum; higher relative return per unit of vol is preferred
    signal_raw = returns / (volatility + 1e-6)

    # Apply a long-term decaylinear filter to smooth the signal and reduce 
    # excessive turnover (turnover_reg penalty reduction)
    # 120-day horizon forces the selection to look for persistent alpha
    smoothed = DECAYLINEAR(signal_raw, 120)

    # Final cross-sectional ranking to standardize the alpha signal
    # ZSCORE ensures that the factor is market-neutral and robust to 
    # cross-sectional outliers across the liquid 50-name universe
    return ZSCORE(smoothed)