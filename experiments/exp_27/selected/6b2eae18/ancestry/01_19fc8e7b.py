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
    
    # 1. Institutional Flow: Return-Volume correlation captures participation bias
    # Use 30 days to measure persistent institutional interest rather than noise
    ret = close.pct_change()
    flow = CORR(ret, vol, 30)
    
    # 2. Microstructure: Parkinson Volatility provides robust intraday dispersion
    # Captures price range relative to volume, filtering for liquidity-rich regimes
    parkinson_vol = (np.log(high / low + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
    
    # 3. Abnormal Volume: Detects rebalancing intensity relative to long-term mean
    vol_ma = TS_MEAN(vol, 60)
    abnormal_vol = vol / (vol_ma + 1e-9)
    
    # 4. Composite Signal: Flow interaction with volume and range volatility
    # Nonlinear interaction helps isolate institutional drift from random walks
    # Sign-based flow interaction prevents directional noise from overpowering the signal
    raw_signal = (flow * abnormal_vol) / vol_adj
    
    # 5. Temporal Decay: Sharpened to 15 bars for higher information horizon responsiveness
    # This reduces signal stickiness (autocorrelation) and enhances turnover-adjusted alpha
    smoothed = DECAYLINEAR(raw_signal, 15)
    
    # Final cross-sectional ranking provides stable inputs for beta-neutral projection
    # RANK ensures robustness to outliers in the beta-neutral book construction
    return RANK(smoothed)