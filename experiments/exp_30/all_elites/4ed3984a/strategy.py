from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns for cross-sectional operations
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Calculate beta to obtain residual returns (idiosyncratic component)
    # Using 250 bars to capture stable long-term stock-market sensitivity
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt

    # Macro-conditioning: use USDRUB trend as a proxy for market-wide FX sentiment
    # A 60-bar window provides a stable trend signal
    fx_trend = usdrub.rolling(60).mean().pct_change(20)

    # Normalize by liquidity (median volume over 60 bars) to weight by tradeable capacity
    # Using median volume minimizes the impact of extreme one-day volume spikes
    liquidity = TS_MEAN(val, 60)
    
    # Combine idiosyncratic momentum with FX macro trend
    # This interaction filters for assets whose idiosyncratic behavior aligns with macro-regime shifts
    raw_alpha = (resi_ret * fx_trend) / (liquidity + 1e-9)

    # Smoothing factor to lower signal churn and stabilize autocorrelation
    # Decay of 20 bars balances responsiveness with necessary stability
    smoothed_alpha = EMA(raw_alpha, 20)

    # Final cross-sectional normalization provides a robust ranking
    # ZSCORE ensures the signal is centered and scaled across the universe
    return ZSCORE(smoothed_alpha)