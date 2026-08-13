from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations; memory-efficient and past-aware
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Overnight Gap Signal (Microstructure): Captures short-term information diffusion
    # Using ZSCORE for cross-sectional robustness against extreme tail events
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))

    # 2. Path Quality: Parkinson Range Volatility (60-day) normalized trend consistency
    # Provides a measure of signal conviction rather than raw price movement
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity/Reversal Proxy: Corwin-Schultz spread via high-low volatility
    # High spread is a proxy for illiquidity friction, often preceding mean reversion
    beta_cs = (np.log(high / (low + 1e-9))**2).rolling(20).sum()
    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
    liquidity_factor = RANK(-spread)

    # 4. Signal Synthesis: Dynamic combination of components
    # Weighted by component nature: trend and gap are more persistent than spread
    raw_signal = (0.4 * trend_consistency + 0.3 * overnight_gap + 0.3 * liquidity_factor)

    # 5. Smoothing and Autocorrelation Control: Increased window (180) to reduce signal turnover
    # Longer decay effectively stabilizes the ranking and lowers the turnover penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 180)

    # 6. Regime Filter: Sigmoid-based market trend normalization
    # Avoids hard thresholds that force signal-to-zero in noisy volatility regimes
    mkt_mom = mkt_ret.rolling(60).mean() / (mkt_ret.rolling(60).std() + 1e-9)
    regime_mask = 2.0 * (1.0 / (1.0 + np.exp(-3.0 * mkt_mom)) - 0.5)
    
    # Combine signal with regime mask for defensive posture during market stress
    final_signal = smoothed_signal * regime_mask

    # Return final output as cross-sectional ranking
    return RANK(final_signal)