from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for wide-format operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: VWAP-to-Close divergence
    # Measures intraday price pressure; divergence from VWAP often reveals institutional flow
    v_pressure = (c - vwap) / (c + 1e-9)

    # 2. Idiosyncratic Residual Momentum
    # Use 250-day window for stable beta estimation to isolate stock-specific alpha
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    mom_resid = resid_ret.rolling(60).mean() / (resid_ret.rolling(60).std() + 1e-9)

    # 3. Regime Filter: Market Volatility Dampener
    # Normalize alpha by market volatility to prevent overweighting in unstable regimes
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_adjustment = 1.0 / (1.0 + mkt_vol.rolling(20).mean())

    # 4. Signal Synthesis: Combined alpha
    # Balanced weights to capture both microstructure friction and durable momentum
    raw_alpha = (0.5 * mom_resid) + (0.5 * v_pressure)

    # 5. Smoothing: Use 120-day EMA to significantly lower turnover penalty
    # Enforces focus on durable anomalies rather than high-churn tactical shifts
    smoothed_alpha = EMA(raw_alpha * regime_adjustment, 120)

    # Final cross-sectional ranking
    return RANK(smoothed_alpha)