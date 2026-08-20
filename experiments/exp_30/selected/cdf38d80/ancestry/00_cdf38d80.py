from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Overnight gap return (previous close to open) captures overnight sentiment
    overnight_ret = (o / SHIFT(c, 1)) - 1
    # Intraday momentum (open to current close) captures daily trend
    intraday_ret = (c / o) - 1
    # Price pressure: relative gap between close and vwap (liquidity-based reversal)
    pressure = (c / v) - 1
    
    # Raw reversal signal: combining components
    reversal_signal = - (overnight_ret + intraday_ret + pressure)
    
    # Amihud Illiquidity: |ret| / volume_rubles
    # Used to weight the reversal: higher friction implies more potential for mean reversion
    amihud = (ret.abs() / val.replace(0, 1e-6))
    
    # Interaction: Liquidity friction * Reversal signal
    # We use a 60-bar EMA to smooth this interaction, reducing noise and turnover
    # Alpha=1/60 corresponds to a persistence horizon compatible with execution
    smoothed_alpha = EMA(reversal_signal * amihud, 60)
    
    # Final cross-sectional normalization for stable ranking
    # ZSCORE ensures that we pick the top names while accounting for volatility
    return ZSCORE(smoothed_alpha)