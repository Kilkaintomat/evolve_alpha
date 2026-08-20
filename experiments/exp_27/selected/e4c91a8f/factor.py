from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and range data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate Parkinson volatility to normalize for range-based risk
    # This is more robust to intraday price spikes than standard deviation
    log_range = (np.log(h / l)**2) / (4 * np.log(2))
    vol_parkinson = log_range.rolling(20).mean().pow(0.5)
    
    # Calculate daily turnover ratio shift to capture institutional flow pressure
    # Turnover ratio is a strong proxy for liquidity-based flow, avoiding price-only bias
    turnover_ratio = v / panel['value'].unstack('secid').replace(0, np.nan)
    flow_signal = turnover_ratio.diff(1)
    
    # Apply heavy decay to reduce signal churn (turnover optimization)
    # ZSCORE ensures stable cross-sectional ordering for the beta-neutral projection
    smoothed_flow = DECAYLINEAR(flow_signal, 30)
    
    # Final signal: cross-sectional Z-score of flow adjusted by range volatility
    # This captures the direction of institutional accumulation relative to price dispersion
    factor = ZSCORE(smoothed_flow / (vol_parkinson + 1e-9))
    
    return factor