from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, EMA, RSQUARE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap (log distance)
    # Use RANK instead of ZSCORE for distribution robustness
    overnight_gap = np.log(o / (c.shift(1) + 1e-9))
    gap_signal = RANK(overnight_gap)

    # 2. Path Quality: Parkinson trend consistency
    # 20-bar window provides a stable estimate of range-based volatility
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(20, min_periods=10).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Residualized Volume-Weighted Momentum
    # Subtract market exposure to focus on idiosyncratic momentum
    beta = REGBETA(ret, mkt_ret, 60)
    mom_raw = (c / c.shift(60) - 1)
    mom_res = mom_raw - (beta * mkt_ret.rolling(60).mean())
    vol_ma = vol.rolling(60).mean()
    mom_weighted = RANK(mom_res * RANK(vol_ma))

    # 4. Adaptive Regime Conditioning
    # Tanh-scaled market volatility normalization
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # 5. Signal Synthesis: Weighted combination
    raw_signal = (0.3 * trend_consistency + 0.4 * mom_weighted + 0.3 * gap_signal)

    # 6. Optimized Smoothing: 252-window EMA for long-term persistence
    # This reduces signal turnover and balances the recency-weighting requirement
    persistence = EMA(raw_signal, 252)
    
    # 7. Volatility adjustment layer: 60-day return std for current regime risks
    ret_vol = ret.rolling(60).std() + 1e-9
    final_signal = (persistence / ret_vol) * regime_mask

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(final_signal)