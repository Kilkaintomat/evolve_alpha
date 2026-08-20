from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, ZSCORE, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional analysis
    # Using adj_close for momentum and turnover for liquidity
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turn = panel['turnover'].unstack('secid') # standardized liquidity
    fx = panel['usdrub'].unstack('secid') # macro context for regime tilt
    
    # 1. Momentum component: 20-day price change
    momentum = c - c.shift(20)
    
    # 2. Macro-conditioned tilt: Trend of USDRUB over 20 days
    # Multiplying by trend ensures the momentum signal is aligned with FX regime
    fx_trend = TS_MEAN(DELTA(fx, 1), 20)
    macro_tilt = np.sign(fx_trend)
    
    # 3. Volatility proxy: Parkinson range (log(h/l)^2)
    # Captures daily dispersion more accurately for price-volume interplay
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
    
    # 4. Hybridize momentum with liquidity and volatility adjustments
    # Divide by turnover to proxy microstructure friction, by parkinson for regime scaling
    # Adding macro_tilt to emphasize productive momentum regimes
    signal = (momentum * macro_tilt) / ((turn + 1e-9) * (parkinson + 1e-9))
    
    # 5. Smooth the signal using linear decay to reduce turnover costs
    # 12-bar window balances responsiveness with memory to maintain low autocorr
    smoothed = DECAYLINEAR(signal, 12)
    
    # Enforce cross-sectional stability with ZSCORE
    return ZSCORE(smoothed)