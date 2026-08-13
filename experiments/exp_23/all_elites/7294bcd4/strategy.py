from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for microstructure and residual analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure alpha: VWAP-close divergence
    # Captures intraday pressure; use 1e-6 to avoid division errors
    divergence = (c / (vwap + 1e-6)) - 1.0

    # 2. Volatility-adjusted range
    # Parkinson range volatility captures intraday dispersion better than simple return std
    vol = (np.log(np.maximum(h / l, 1.0001))**2).rolling(20).mean()
    
    # 3. Residualize against market to focus on idiosyncratic alpha
    # Use 60-day window for faster beta adaptation to regime shifts
    beta = REGBETA(ret, mkt, 60)
    resid = ret - beta.shift(1) * mkt

    # 4. Integrate components
    # Divergence acts as the core signal, scaled by idiosyncratic performance and damped by vol
    raw_signal = divergence * resid / (vol + 1e-9)

    # 5. Multi-scale smoothing to balance decay horizon and turnover
    # Mixing short and medium horizons captures signal persistence while reducing churn
    signal_short = DECAYLINEAR(raw_signal, 20)
    signal_med = DECAYLINEAR(raw_signal, 60)
    smoothed = (0.4 * signal_short + 0.6 * signal_med)

    # 6. Final cross-sectional ZSCORE to ensure ranking robustness
    return ZSCORE(smoothed)