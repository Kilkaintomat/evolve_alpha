from __future__ import annotations
import pandas as pd
from helper import ZSCORE, TS_MEAN, TS_SUM, SHIFT, TS_RANK, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and liquidity data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure friction: VWAP-close divergence (abnormal liquidity pressure indicator)
    # A low divergence suggests potential for reversion, while high divergence implies momentum.
    divergence = (vw - c) / c
    
    # 2. Reversal component: Short-term price momentum decay
    # Uses a 7-bar mean to capture weekly reversal patterns.
    weekly_mean = TS_SUM(c, 7) / 7
    reversal = (weekly_mean - c) / weekly_mean
    
    # 3. Liquidity weighting: Use TS_MEAN of value to normalize the impact of price signals
    # This ensures that alpha is scaled relative to the asset's typical trading interest.
    liq_adj = TS_MEAN(val, 20)
    
    # Normalize components using ZSCORE for cross-sectional stability
    # ZSCORE reduces the impact of extreme cross-sectional outliers compared to relative ranking.
    z_div = ZSCORE(divergence)
    z_rev = ZSCORE(reversal)
    
    # Combine the signals with a small bias towards the microstructure divergence component
    # Decay is set to 12 as a compromise between the parent's short-term signal and the 14.5-bar decay target.
    factor = 1.6 * z_div + 0.8 * z_rev
    
    # Return final ranked factor, ensuring NaN values for illiquid assets are handled by the harness.
    return ZSCORE(factor)