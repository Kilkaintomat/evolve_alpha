from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate overnight and intraday reversal components
    # Overnight gap: measure of overnight sentiment
    overnight_ret = (o / SHIFT(c, 1)) - 1
    # Intraday return: measure of intraday momentum/reversal
    intraday_ret = (c / o) - 1
    
    # Volume interaction: calculate abnormal volume to weight reversals
    # Institutional liquidity-taking is often accompanied by high relative volume
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # Combine components: emphasize reversal on high-volume days
    # We invert the sum to trade against the short-term directional bias
    raw_alpha = - (overnight_ret + intraday_ret) * abnormal_vol
    
    # Macro-conditioning: use USDRUB volatility as a damping factor
    # High FX volatility often reduces the efficacy of pure equity reversal signals
    macro_trend = (usdrub / SHIFT(usdrub, 20)).rolling(20).std()
    conditioned_alpha = raw_alpha / (macro_trend + 1e-6)
    
    # Use DECAYLINEAR for signal persistence (90 bars)
    # Long-term smoothing reduces signal churn (turnover) and improves fitness
    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 90)
    
    # Return ZSCORE to provide normalized cross-sectional ranking
    # Ranking ensures that we extract the ordinal signal cleanly across the universe
    return ZSCORE(smoothed_alpha)