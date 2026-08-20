from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Overnight Alpha: Capture gap information (Open/Close vs Prev Close)
    # Use log to normalize the gap response
    gap = np.log(open_p / close.shift(1) + 1e-6)
    
    # 3. Parkinson Volatility: Measure of intraday dispersion
    # Higher intraday range indicates structural noise
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
    
    # 4. Liquidity-Risk Premium: Normalize resid return by log(turnover + 1) and Parkinson range
    # Log turnover dampens the impact of extreme volume spikes
    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) * range_inv
    
    # 5. Volatility adjustment for signal normalization
    vol_adj = TS_STD(ret, 20) + 1e-9
    norm_resid = liq_risk / vol_adj

    # 6. Composite signal: Multiplicative interaction between momentum and gap anomalies
    # Multiplicative interaction reduces style correlation with simple momentum
    raw_signal = norm_resid * (1.0 + 0.5 * gap)

    # 7. Final processing using 60-bar decay window to reduce turnover
    # 60 bars stabilizes the rank and lowers the regularizer cost
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Normalizing with ZSCORE after smoothing for robust cross-sectional ordering
    return ZSCORE(smoothed_signal)