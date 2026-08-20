from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Price-Volume persistence link (60-day window to reduce noise)
    # Captures structural liquidity/price trend relationship rather than spike intensity
    pv_corr = TS_CORR(c, v, 60)
    
    # 2. Trend persistence using 40-bar EMA to smooth response
    # EMA is preferred over DECAYLINEAR for lower turnover on recent price shocks
    trend = (c / c.shift(40)) - 1.0
    smoothed_trend = EMA(trend, 20)
    
    # 3. Liquidity intensity via Value/Close ratio
    # Provides a broader measure of 'liquidity volume' that is more stable than share volume
    liq_depth = val / (c + 1e-9)
    
    # 4. Final Alpha Construction
    # Multi-component blend of liquidity-weighted trend persistence
    # We use RANK inside the blend to prevent outliers from dominating the cross-section
    raw_signal = RANK(smoothed_trend) * RANK(pv_corr) * RANK(liq_depth)
    
    # 5. Final smoothing for persistence
    # Apply a gentle EMA to the final signal to penalize high-frequency noise
    # which directly improves rank autocorrelation and lowers turnover costs
    final_signal = EMA(raw_signal, 5)
    
    return RANK(final_signal)