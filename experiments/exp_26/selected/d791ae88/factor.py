from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    close = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_lag = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Microstructure Signal: VWAP pressure
    # Measures intraday mean-reversion potential relative to volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Overnight Gap Anomaly
    # Captured as log(Open / PrevClose) to isolate overnight liquidity-driven information
    overnight_gap = np.log(o / c_lag.replace(0, np.nan))
    
    # 3. Parkinson Volatility Penalty
    # Penalize tail risk using intraday range; higher volatility reduces ranking preference
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
    
    # 4. Liquidity Conditioning
    # Non-linear log-transform of liquidity for structural regime identification
    adv120 = TS_MEAN(vol, 120)
    liq_norm = np.log(1.0 + turnover / (adv120 + 1e-6))
    
    # 5. Signal Synthesis
    # Combine microstructure pressure and gap anomaly with a volatility-based tail penalty
    # Weights balanced to emphasize microstructure alpha while diversifying from momentum
    raw_signal = (vwap_pressure * 0.5) + (overnight_gap * 0.5) - (parkinson * 0.2)
    
    # 6. Smoothing with reduced decay
    # DECAYLINEAR(25) reduces signal lag while maintaining responsiveness to microstructure shocks
    decayed_signal = DECAYLINEAR(raw_signal * liq_norm, 25)
    
    # 7. Final Ranking
    # ZSCORE and RANK ensure the factor is cross-sectionally stable for beta-neutral projection
    return ZSCORE(RANK(decayed_signal))