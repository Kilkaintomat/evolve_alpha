from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Macro-Regime Filter: Track USDRUB trend to condition the signal
    # Using a 20-day return to identify currency instability regime
    usdrub_ret = usdrub.pct_change(20)
    regime_filter = np.sign(usdrub_ret)
    
    # 2. Institutional Flow: Return-Volume correlation captures participation bias
    # Use 30 days to measure persistent institutional interest rather than noise
    ret = close.pct_change()
    flow = CORR(ret, vol, 30)
    
    # 3. Microstructure: Parkinson Volatility provides robust intraday dispersion
    parkinson_vol = (np.log(high / low + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
    
    # 4. Abnormal Volume: Detects rebalancing intensity
    # Reduced window to 20 for better alignment with short-term liquidity shifts
    vol_ma = vol.rolling(20).mean()
    abnormal_vol = vol / (vol_ma + 1e-9)
    
    # 5. Composite Signal: Flow interaction modulated by macro regime
    # Nonlinear interaction helps isolate institutional drift
    raw_signal = (flow * abnormal_vol) / vol_adj * regime_filter
    
    # 6. Temporal Decay: Increased to 45 bars to reduce autocorrelation and turnover
    # This stabilizes the rankings and reduces the regularizer cost
    smoothed = DECAYLINEAR(raw_signal, 45)
    
    # Final cross-sectional ranking provides stable inputs for beta-neutral projection
    return RANK(smoothed)