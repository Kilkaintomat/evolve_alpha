from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity-risk adjustment
    log_hl = (np.log(high / (low + 1e-6)))**2
    cs_spread = log_hl.rolling(20).mean() / 4.0
    
    # 2. Residual Momentum: Isolate idiosyncratic component with 120d decay for stability
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 3. Macro-Tilt: Gradient-based Brent sensitivity instead of binary thresholding
    brent_ret = (brent / brent.shift(1) - 1.0)
    macro_trend = EMA(brent_ret, 60)
    
    # 4. Volatility regime scaling: Parkinson range term-structure ratio
    parkinson = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_struct = EMA(parkinson, 20) / (EMA(parkinson, 120) + 1e-6)
    
    # 5. Composite signal synthesis: Momentum + Dividend acceleration scaled by macro and vol
    div_accel = div_yield.diff(60) # Captures payout growth shifts
    raw_signal = (momentum + 0.3 * div_accel) * macro_trend
    
    # Normalize by liquidity spread and vol structure
    scaled_signal = raw_signal / ((np.sqrt(cs_spread) + 1e-6) * vol_struct)

    # 6. Final signal smoothing to improve rank-autocorrelation and lower turnover costs
    smoothed_signal = EMA(scaled_signal, 5)

    # 7. Final cross-sectional ranking
    return RANK(smoothed_signal)