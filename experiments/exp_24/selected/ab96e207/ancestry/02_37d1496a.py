from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Microstructure: Corwin-Schultz spread proxy (high/low price ratio volatility)
    # Measures liquidity-driven cost pressure; 5-day window for more stable microstructure estimation
    beta_cs = (np.log(high / (low + 1e-9))**2).rolling(5).sum()
    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
    liquidity_factor = RANK(-spread)

    # 4. Regime Filter: Z-score normalized market momentum dampener
    # Prevents extreme sign-flips by using linear clipping instead of tanh
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = (mkt_mom / mkt_vol).clip(-2, 2) / 2.0

    # 5. Signal Synthesis: Combined trend, gap, and liquidity components
    raw_signal = (0.35 * trend_consistency + 0.3 * overnight_gap + 0.35 * liquidity_factor)

    # 6. Recursive Smoothing: Increased windows to 252/504 to reduce signaling turnover
    # This aligns the internal horizon with the primary fitness recency weight
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 252) + 0.5 * DECAYLINEAR(raw_signal, 504)) * regime_mask

    # 7. Final Tail-Risk Management: Volatility-of-Volatility dampener
    # Protects against holding high-volatility, low-liquidity stocks using a rolling range of Parkinson vols
    parkinson_vol = np.sqrt(log_range.rolling(20).mean())
    vol_of_vol = parkinson_vol.rolling(20).std() + 1e-9
    final_signal = smoothed_signal / (1.0 + ZSCORE(vol_of_vol).clip(0, 5))

    # Cross-sectional rank return for long-only book participation
    return RANK(final_signal)