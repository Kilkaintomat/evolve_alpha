from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, DECAYLINEAR, REGBETA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data primitives for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    c_lag = c.shift(1)
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Alpha: Intraday pressure and Overnight Gap logic
    intra_drift = (c / o) - 1.0
    overnight_gap = (o / c_lag) - 1.0
    conviction = (ret * v).rolling(20).mean() / (v.rolling(20).mean() + 1e-9)
    micro_signal = (intra_drift + 0.5 * overnight_gap) * conviction

    # 2. Liquidity-conditioned trend component (Amihud)
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liq_factor = 1.0 / (1.0 + 5.0 * amihud)

    # 3. Alpha Synthesis & Smoothing
    raw_alpha = micro_signal * liq_factor
    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)

    # 4. Beta-Neutralization
    # Ensure the signal is idiosyncratic
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = smoothed_alpha - (beta.shift(1) * mkt)

    # 5. Volatility Regime-Gate and Trend Filter
    # Parkinson range vs realized volatility ratio for microstructure noise detection
    parkinson = ((np.log(h) - np.log(l))**2).rolling(60).mean().pow(0.5)
    realized_vol = TS_STD(ret, 60)
    vol_gate = parkinson / (realized_vol + 1e-9)
    
    # Regime-switching filter based on 20-day return momentum
    trend_filter = np.sign(TS_MEAN(ret, 20))
    
    # Apply gate and filter to the neutral alpha
    final_signal = (neutral_alpha * trend_filter) / (vol_gate + 1e-9)

    # Final cross-sectional normalization ensures ranking consistency for the Beta-Neutral book
    return ZSCORE(final_signal)