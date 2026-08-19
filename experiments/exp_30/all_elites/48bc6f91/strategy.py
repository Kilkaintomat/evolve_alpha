from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and volume data for microstructure calculation
    # Using volume/VWAP as a proxy for liquidity pressure
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    # Volume/VWAP ratio captures abnormal trading pressure relative to transaction price
    liquidity_pressure = vol / vwap.replace(0, 1e-6)
    
    # Calculate short-term USDRUB momentum to provide regime-switching context
    # This modulates the factor strength based on recent FX trends (30 bars)
    usdrub = panel['usdrub'].groupby(level='begin').first()
    fx_trend = usdrub.pct_change(30)
    
    # Smooth the liquidity pressure metric using a 30-bar window to reduce noise
    # while maintaining responsiveness to recent market microstructure
    smoothed_pressure = EMA(liquidity_pressure, 30)
    
    # Interaction: Liquidity pressure * FX trend
    # Betting against high abnormal volume during trending FX regimes captures
    # liquidity-driven reversals and micro-anomalies
    factor = -1.0 * smoothed_pressure.mul(fx_trend, axis=0)
    
    # Return ZSCORE to provide a continuous cross-sectional ranking
    # This normalizes the output across the universe to improve tail-separation
    return ZSCORE(factor)