from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Enhanced Liquidity: Corwin-Schultz spread proxy with 60-day Amihud penalty
    beta_cs = (np.log(high/low)**2).rolling(10).sum()
    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
    amihud = (ret.abs() / (val + 1e-9)).rolling(60, min_periods=20).mean()
    liquidity_factor = RANK(-spread * RANK(amihud))

    # 4. Regime Filter: Market momentum sigmoid dampener
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(10.0 * mkt_mom)

    # 5. Signal Synthesis: Combined trend, gap, and liquidity indicators
    raw_signal = (0.4 * trend_consistency + 0.3 * overnight_gap + 0.3 * liquidity_factor)

    # 6. Beta Residualization: Neutralize market-beta influence to improve B2 book
    # Estimate beta on 250 bars and subtract the market component
    beta = REGBETA(raw_signal, mkt_ret, 250)
    beta_neutral_signal = raw_signal - beta.shift(1) * mkt_ret

    # 7. Adaptive Smoothing: Shortened decay window (60d) to match observed 2.5d IC horizon
    # Followed by EMA for stability to reduce annual signal turnover
    smoothed_signal = EMA(DECAYLINEAR(beta_neutral_signal, 60), 20) * regime_mask

    # 8. Volatility adjustment to manage scale stability
    std_adj = ret.rolling(30, min_periods=10).std() + 1e-9
    final_signal = smoothed_signal / (1.0 + RANK(std_adj))

    # Final cross-sectional rank for long-only book participation
    return RANK(final_signal)