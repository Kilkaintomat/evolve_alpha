from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_lag = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Microstructure Signal: VWAP pressure
    # Measures intraday mean-reversion potential
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Overnight Gap Anomaly
    # Captured as log(Open / PrevClose) to isolate overnight liquidity-driven information
    overnight_gap = np.log(o / c_lag.replace(0, np.nan))
    
    # 3. Amihud Illiquidity conditioning
    # Use abs(ret)/value to filter for noisy low-liquidity names
    amihud = (ret.abs() / (value + 1e-9)).rolling(20).mean()
    liq_filter = 1.0 / (1.0 + amihud * 1e6)
    
    # 4. Parkinson Volatility Dampener
    # Use range-based volatility to dampen high-risk regimes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + parkinson * 5.0)
    
    # 5. Non-linear signal synthesis
    # Combine microstructure and gap components, then scale by liquidity and volatility
    raw_signal = (vwap_pressure + overnight_gap) * liq_filter * vol_dampener
    
    # 6. Smoothing with reduced decay
    # DECAYLINEAR(15) improves responsiveness to rapid microstructure shifts
    decayed_signal = DECAYLINEAR(raw_signal, 15)
    
    # 7. Final cross-sectional ranking
    # ZSCORE and RANK ensure the factor is cross-sectionally stable for beta-neutral projection
    return ZSCORE(RANK(decayed_signal))