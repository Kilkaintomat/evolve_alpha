from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data into wide format (begin x secid) for cross-sectional operations
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    turn = panel["turnover"].unstack("secid")

    # 1. Idiosyncratic Return Isolation
    # 60-bar window balances noise reduction with MOEX regime responsiveness [window_tuning]
    resid_ret = REGRESI(ret, mkt_ret, 60)

    # 2. Dynamic Liquidity-Fair Price Deviation
    # EMA(20) provides a 2-day liquidity-weighted valuation anchor
    smooth_val = EMA(val, 20)
    smooth_vol = EMA(vol, 20)
    price_anchor = smooth_val / (smooth_vol + 1e-9)
    # ZSCORE ensures the valuation gap is comparable across names
    z_price = ZSCORE(vwap - price_anchor)

    # 3. Short-Term Stochastic Position (RSV)
    # 30-bar window captures mean-reversion in the 3-day window
    win_fast = 30
    rsv = (c - TS_MIN(lo, win_fast)) / (TS_MAX(h, win_fast) - TS_MIN(lo, win_fast) + 1e-12)
    z_rsv = ZSCORE(rsv - 0.5)

    # 4. Idiosyncratic Velocity
    # SLOPE_T(15) provides a slightly longer trend filter to reduce churn [idiosyncratic_velocity]
    z_vel = ZSCORE(SLOPE_T(resid_ret, 15))

    # 5. Conviction Gating: Price-Turnover Correlation
    # Switched to RANK(CORR) to robustify against outliers [non_linear_gating]
    pv_conviction = RANK(CORR(c, turn, 30))

    # 6. Tail-Risk Adjustment (Skewness)
    # Penalize names with extreme negative skewness to avoid 'falling knife' scenarios
    skew_penalty = RANK(TS_SKEW(ret, 60))

    # 7. Signal Synthesis with Moderated Tail Capture
    # Reduced power to 1.15 to stabilize block IC [rank_ic_dispersion]
    p = 1.15
    sig_price = SIGN(z_price) * SIGNEDPOWER(ABS(z_price), p)
    sig_rsv = SIGN(z_rsv) * SIGNEDPOWER(ABS(z_rsv), p)
    sig_vel = SIGN(z_vel) * SIGNEDPOWER(ABS(z_vel), p)
    
    # Composite signal weighted by volume conviction and penalized for skewness
    combined_raw = (sig_price + sig_rsv + sig_vel) * (1.0 + pv_conviction) - skew_penalty

    # 8. Adaptive Volatility Normalization
    # Using a 60-bar standard deviation of residuals to normalize signal impact
    vol_penalty = RANK(TS_STD(resid_ret, 60))
    norm_signal = ZSCORE(combined_raw) / (1.5 + vol_penalty)

    # 9. Final Smoothing and Ranking
    # Reduced window to 2 to improve responsiveness and reduce [autocorrelation_bottleneck]
    return DECAYLINEAR(RANK(norm_signal), 2)