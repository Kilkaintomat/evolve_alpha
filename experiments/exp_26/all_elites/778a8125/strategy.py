from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Structural Alpha: 60-day Amihud Illiquidity (shortened from 120-day for better regime match)
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()

    # 2. Conviction-Weighted Trend: 60-day EMA to smooth momentum and reduce churn
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = EMA(ret * vol_norm, 60)

    # 3. Overnight Gap: Capture leakage; normalized by turnover to ensure only liquid info
    gap = (open_p / close_prev) - 1.0
    gap_signal = gap * RANK(vol_norm)

    # 4. Lead-Lag: Cross-sectional sensitivity to lagged market returns
    # Captures name-specific beta response beyond simple market-level beta
    lead_lag = ret.shift(1) * mkt_ret

    # 5. Volatility Scaling: Normalize signals to prioritize consistent risk-adjusted returns
    # Using 20-day rolling vol as a dampenener
    vol_scale = 1.0 / (TS_STD(ret, 20) + 1e-9)

    # 6. Signal Synthesis: Combine trend, gap, and liquidity components
    # Non-linear combination via ZSCOREs to balance components
    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * ZSCORE(gap_signal) + 0.2 * ZSCORE(lead_lag) - 0.1 * ZSCORE(amihud)) * vol_scale

    # Final Ranking: Output for beta-neutral index/residual construction
    # Use RANKing to ensure robustness against outliers and consistent distribution
    return RANK(raw_signal)