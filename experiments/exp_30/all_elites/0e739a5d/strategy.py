from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, ZSCORE, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for calculation
    # Using adj_close for return-based metrics, value for liquidity
    c = panel['adj_close'].unstack('secid')
    v = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate Amihud-style liquidity: absolute return / ruble volume
    # This measures how much price moves per unit of ruble trading
    ret = c.pct_change(1)
    amihud = (ret.abs() / (v + 1e-6)).rolling(window=60).mean()
    
    # Calculate macro trend: USDRUB return trend over 60 bars
    # We use USDRUB to capture currency-related market regime shifts
    usd_trend = usdrub.pct_change(60).mean(axis=1)
    
    # Interaction: Liquidity conditioned by macro trend
    # Stocks with low liquidity (high Amihud) during FX-driven stress often underperform
    # We apply decay to ensure the signal is persistent and doesn't churn
    factor = DECAYLINEAR(amihud.multiply(usd_trend, axis=0), 60)
    
    # Return ZSCORE to ensure consistent cross-sectional ranking
    # ZSCORE handles different volatility regimes across names
    return ZSCORE(factor)