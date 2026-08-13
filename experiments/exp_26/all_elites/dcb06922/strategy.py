from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs to wide format
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Price Impact Proxy: Amihud-like measure of price movement per unit volume
    # High values indicate lower liquidity/higher cost to execute
    price_impact = (ret.abs() / (value + 1e-6)).rolling(20).mean()
    
    # 2. Liquidity filter: Smooth volume to identify stable liquidity regimes
    # Use a sigmoid mapping to avoid binary thresholds and rank discontinuities
    mean_vol = TS_MEAN(volume, 60)
    liquidity_score = 1.0 / (1.0 + np.exp(-(mean_vol - mean_vol.mean()) / (mean_vol.std() + 1e-6)))
    
    # 3. Microstructure Signal: Price impact conditioned by the liquidity regime
    # We look for high price impact in historically liquid names to spot anomalies
    raw_signal = price_impact * liquidity_score
    
    # 4. Persistence: Smooth the signal to maintain low turnover
    # Increased window to 60 days to prioritize persistence over short-term noise
    smoothed_signal = EMA(raw_signal, 60)
    
    # 5. Cross-sectional normalization
    # ZSCORE ensures stability for the beta-neutral book construction
    return ZSCORE(smoothed_signal)