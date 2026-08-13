from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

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
    # Captures mean-reversion and diffusion in opening gaps
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Parkinson range provides robust intraday volatility estimate vs standard deviation
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity Metric: Log-scaled Amihud to stabilize liquidity ranking
    amihud = np.log(ret.abs() / (val + 1e-9) + 1e-9).rolling(20).median()
    liquidity_factor = RANK(-amihud)

    # 4. Regime Filter: Market-vol-normalized trend
    # Faster market-momentum adjustment to dampen signals during high volatility regimes
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(2.0 * mkt_mom / mkt_vol)

    # 5. Signal Synthesis: Combined trend, gap, and liquidity components
    raw_signal = (0.4 * trend_consistency + 0.3 * overnight_gap + 0.3 * liquidity_factor)

    # 6. Recursive Smoothing: Long decay to minimize churn and optimize turnover penalty
    # Using composite DECAYLINEAR for persistent, low-turnover information
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 180) + 0.5 * DECAYLINEAR(raw_signal, 360)) * regime_mask

    # 7. Final Tail-Risk Management: 60-day vol adjust
    # Protects the book from holding high-volatility, low-liquidity lottery stocks
    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
    final_signal = smoothed_signal / std_adj

    # Cross-sectional rank return for long-only book participation
    return RANK(final_signal)