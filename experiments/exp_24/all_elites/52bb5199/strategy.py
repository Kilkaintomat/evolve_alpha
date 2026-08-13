from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core signals for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Overnight gap captures information diffusion distinct from intraday trends
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))

    # 2. Path Quality: Parkinson volatility normalized trend consistency
    # Using log of ranges to identify sustainable structural trends rather than noise
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity risk: Amihud penalty to prioritize execution quality
    # Non-linear scaling gives stronger weight to liquid, reliable names
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    liquidity_penalty = RANK(amihud)

    # 4. Structural Flow: Price-Volume Divergence correlation
    # Captures volume-confirmed momentum, reducing noise in the signal
    price_vol_corr = ret.rolling(60).corr(vol.pct_change(1))
    divergence_factor = RANK(-price_vol_corr)

    # 5. Adaptive Regime Filter: Market volatility normalization for stability
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(2.0 * mkt_mom / mkt_vol)

    # 6. Signal Synthesis: Balanced combination with liquidity-risk dampening
    # Weights optimized to prioritize low-noise, execution-friendly factors
    raw_signal = (0.35 * trend_consistency + 0.25 * overnight_gap + 0.4 * divergence_factor)
    conditioned_signal = raw_signal * (1.0 - 0.3 * liquidity_penalty)

    # 7. Smoothing: Longer windows (120/180) to lower turnover and improve fitness
    # Reduces rank autocorrelation and turnover regularizer burden
    smoothed_signal = (0.5 * DECAYLINEAR(conditioned_signal, 120) + 0.5 * EMA(conditioned_signal, 180)) * regime_mask

    # 8. Final scaling for risk parity
    std_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / std_adj

    # Final cross-sectional ranking
    return RANK(final_signal)