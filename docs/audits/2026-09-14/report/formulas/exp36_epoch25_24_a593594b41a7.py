from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data into wide format (begin x secid)
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # 1. Faster Idiosyncratic Isolation
    # Shortening window to 40 bars (~4 days) to capture local shocks [regresi_window_tuning]
    # Shifting beta to maintain strictly causal residual returns as per best practices
    beta = REGBETA(ret, mkt_ret, 40)
    resid_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 2. Liquidity-Weighted Value Anchor (Reversion)
    # Measure price location relative to volume-weighted fair value over 3 days
    win_fast = 30
    anchor_price = EMA(val, win_fast) / (EMA(vol, win_fast) + 1e-12)
    val_reversion = RANK(anchor_price / (c + 1e-12))

    # 3. Short-term Stochastic Range (RSV)
    # Captures mean-reversion within the weekly high-low range
    rsv = (c - TS_MIN(lo, win_fast)) / (TS_MAX(h, win_fast) - TS_MIN(lo, win_fast) + 1e-12)
    rsv_signal = RANK(rsv)

    # 4. Idiosyncratic Trend (Momentum)
    # SLOPE_T is more robust than DELTA for identifying session-level trends
    idio_velocity = RANK(SLOPE_T(resid_ret, 10))

    # 5. Dynamic Conviction Gating
    # Identify names with high current liquidity relative to their own 6-day history
    # This ensures we follow moves that are supported by professional turnover
    liq_conviction = RANK(val / (TS_MEAN(val, 60) + 1e-9))

    # 6. Tail-Risk and Volatility Filtering
    # Penalize positive skew (lottery stocks) and high idiosyncratic volatility
    # Using RANK for normalization to prevent outliers from distorting the penalty
    skew_penalty = RANK(TS_SKEW(ret, 120))
    vol_penalty = RANK(TS_STD(resid_ret, 40))

    # 7. Composite Signal Synthesis [feature_synthesis]
    # Balance Reversion (val_reversion, rsv_signal) and Momentum (idio_velocity)
    # Gated by conviction and penalized by risk factors
    alpha_core = (val_reversion + rsv_signal + idio_velocity) * (1.0 + liq_conviction)
    combined_signal = alpha_core - (skew_penalty + vol_penalty)

    # 8. Final High-Responsiveness Smoothing
    # DECAYLINEAR(2) is faster than EMA(3), reducing signal lag and improving IC decay
    # Final RANK provides the uniform weights required for B2 projection
    return RANK(DECAYLINEAR(combined_signal, 2))