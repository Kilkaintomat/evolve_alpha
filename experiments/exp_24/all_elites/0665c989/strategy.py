from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, RSQUARE_T, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    # Use RANK to keep influence cross-sectionally stable.
    overnight_gap = RANK(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Beta Residualization: Neutralize market beta for purer alpha capture
    # REGBETA captures sensitivities, shift(1) prevents look-ahead.
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 3. Path Quality: Parkinson-vol-normalized trend consistency
    # Aligning windows to 60 days for structural stability.
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Volatility Dampener: Use Parkinson range volatility (60-bar)
    # Reduces sensitivity to sudden intraday spikes.
    vol_dampener = 1.0 / (1.0 + RANK(parkinson))

    # 5. Adaptive Regime Filter: Market volatility-normalized conditioning
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 6. Signal Synthesis: Combine res_ret (alpha) and trend_consistency
    raw_signal = (0.3 * RANK(res_ret) + 0.3 * trend_consistency + 0.4 * overnight_gap) * vol_dampener
    
    # 7. Recursive Smoothing: DECAYLINEAR windows for turnover reduction
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 240) + 0.5 * DECAYLINEAR(raw_signal, 480)) * regime_mask
    
    # Return final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_signal)