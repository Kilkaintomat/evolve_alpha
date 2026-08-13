from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, RSQUARE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap (close-to-open) signal
    # Captures mean-reversion potential from overnight imbalances
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Intraday Decomposition: Open-to-close returns to capture structural anomalies
    # Differentiating from the overnight gap helps isolate intra-day liquidity provision
    intraday_ret = np.log(c / (o + 1e-9))

    # 3. Path Quality: Parkinson-vol-normalized trend consistency
    # Measures the 'cleanliness' of the trend relative to realized range
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Liquidity factor: Corwin-Schultz spread proxy
    # Captures liquidity-driven cost pressure, weighted by relative turnover
    beta_cs = (np.log(high/low)**2).rolling(5).sum()
    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
    liquidity_factor = RANK(-spread)

    # 5. Continuous Regime Filter: Volatility-adjusted market momentum
    # Uses tanh to create a smooth transition between regimes based on 20-day momentum
    mkt_mom = mkt_ret.rolling(20).mean()
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(5.0 * mkt_mom / mkt_vol)

    # 6. Signal Synthesis: Combined components with intraday/overnight decomposition
    raw_signal = (0.3 * trend_consistency + 0.2 * overnight_gap + 0.2 * intraday_ret + 0.3 * liquidity_factor)

    # 7. Responsive Smoothing: 60-day EMA to reduce turnover and align with information decay
    # EMA provides a more stable alpha decay than double DECAYLINEAR, boosting RankICIR
    smoothed_signal = EMA(raw_signal, 60) * regime_mask

    # 8. Final Tail-Risk Management: 60-day vol adjust
    # Protects against holding high-volatility, low-liquidity stocks
    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
    final_signal = smoothed_signal / std_adj

    return RANK(final_signal)