from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, EMA, RSQUARE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for efficient cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap (log distance)
    # RANK ensures robustness against extreme overnight price shocks
    overnight_gap = np.log(o / (c.shift(1) + 1e-9))
    gap_signal = RANK(overnight_gap)

    # 2. Path Quality: Parkinson trend consistency
    # 20-bar window provides a stable estimate of range-based volatility
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(20, min_periods=10).mean()
    trend_consistency = RANK(RSQUARE_T(c, 20) / (parkinson + 1e-9))

    # 3. Microstructure Anomaly: Liquidity-Beta
    # Using Amihud-like measure combined with relative turnover to capture microstructure friction
    amihud = (ret.abs() / (vol + 1e-9))
    liquidity_anomaly = RANK(amihud) * RANK(turnover)

    # 4. Residualized Momentum
    # Subtract market beta to focus on idiosyncratic momentum rather than broad-market exposure
    beta = REGBETA(ret, mkt_ret, 60)
    mom_raw = (c / c.shift(60) - 1)
    mom_res = mom_raw - (beta * mkt_ret.rolling(60).mean())
    vol_ma = vol.rolling(60).mean()
    mom_weighted = RANK(mom_res * RANK(vol_ma))

    # 5. Signal Synthesis: Combined anomaly components
    raw_signal = (0.25 * trend_consistency + 0.30 * mom_weighted + 0.20 * gap_signal - 0.25 * liquidity_anomaly)

    # 6. Persistence Optimization: Increased decay to reduce churn
    # Using a long-half-life EWMA increases information horizon and lowers signal turnover
    smoothed_signal = raw_signal.ewm(halflife=500, adjust=False).mean()

    # 7. Adaptive Adjustment: Regime-aware scaling
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    ret_vol = ret.rolling(60).std() + 1e-9
    final_signal = (smoothed_signal / ret_vol) * np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(final_signal)