from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['turnover'].unstack('secid')

    # 1. Microstructure Pressure: Gap (Open/Close) + Deviation (Close/VWAP-proxy)
    # Using the high-low range as a Parkinson-like volatility proxy to normalize the pressure
    # This captures intraday order flow exhaustion more efficiently than simple return regression
    range_vol = (high - low) / (close + 1e-6)
    pressure = (close - o) / (close + 1e-6)
    
    # Normalize pressure using volatility to focus on idiosyncratic microstructure extremes
    # The division by rolling volatility adapts to regime-specific price dispersion
    vol_norm_pressure = pressure / (range_vol.rolling(20).mean() + 1e-6)
    
    # 2. Liquidity Scaling: Apply log-turnover scaling to prioritize consistent liquid names
    # Smoothing volume helps reduce the impact of transient liquidity shocks
    liq_adj = LOG(v.rolling(20).mean() + 1e-6)
    
    # 3. Integrate and smooth signal
    # A shorter 8-bar EMA increases sensitivity to recent momentum exhaustion
    # This reduces signal lag while maintaining a stable enough core for the T+1 book
    raw_alpha = EMA(vol_norm_pressure * liq_adj, 8)
    
    # 4. Standardize and rank for the long-only harness
    # ZSCORE improves the robustness of the ranking against outliers in microstructure data
    return RANK(ZSCORE(raw_alpha))