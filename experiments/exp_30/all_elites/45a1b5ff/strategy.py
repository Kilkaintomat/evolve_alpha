from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional analysis
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Liquidity-Conditioned Reversal Mechanism
    # Price pressure: relative gap between close and vwap (liquidity-based reversal)
    # A negative pressure (c < vwap) predicts a snap-back in liquidity-driven pricing
    pressure = (c / vwap) - 1
    
    # Amihud Illiquidity: |ret| / volume_rubles
    # This captures liquidity frictions; high illiquidity often amplifies mean reversion
    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(20).mean()
    
    # Combine price pressure and liquidity friction to identify under-priced liquidity premiums
    # We inverse the components to capture reversal dynamics
    raw_alpha = -1.0 * pressure * amihud
    
    # Exponential smoothing to lower turnover and autocorrelation (decay 60 bars)
    # This increases the decay horizon and lowers commission costs significantly
    smoothed_alpha = EMA(raw_alpha, 60)
    
    # Final cross-sectional normalization ensures stable rankings per bar
    return ZSCORE(smoothed_alpha)