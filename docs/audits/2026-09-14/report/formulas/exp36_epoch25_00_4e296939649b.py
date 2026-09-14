from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data into wide format (begin x secid) for cross-sectional operations
    # Using vwap, value, and volume for liquidity-weighted anchors
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    turn = panel["turnover"].unstack("secid")

    # 1. Multi-Scale Idiosyncratic Return Isolation
    # 60-bar window captures stable beta for MOEX names while SHIFT(1) ensures causality [window_tuning]
    beta_60 = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - SHIFT(beta_60, 1) * mkt_ret

    # 2. Liquidity-Fair Value Spread (Reversion)
    # Uses 30-bar EMA anchor to find relative ruble-value mispricing [strategy_mutation]
    smooth_val = EMA(val, 30)
    smooth_vol = EMA(vol, 30)
    # Avoid division by zero with small epsilon
    price_anchor = smooth_val / (smooth_vol + 1e-12)
    # LOG ratio of fair price to current close provides a stable value signal
    z_value = ZSCORE(LOG(price_anchor / (c + 1e-12)))

    # 3. Short-Term Stochastic Position (State)
    # 20-bar window (~2 days) captures immediate mean-reversion exhaustion points
    win_fast = 20
    rsv = (c - TS_MIN(lo, win_fast)) / (TS_MAX(h, win_fast) - TS_MIN(lo, win_fast) + 1e-12)
    z_rsv = ZSCORE(rsv - 0.5)

    # 4. Idiosyncratic Momentum (Velocity)
    # 15-bar slope captures the immediate idiosyncratic trend direction [idiosyncratic_velocity]
    z_vel = ZSCORE(SLOPE_T(resid_ret, 15))

    # 5. Robust Conviction Gating
    # Ranking the price-turnover correlation makes the gate outlier-resistant [non_linear_gating]
    # 40-bar correlation ensures consistent volume participation is detected
    pv_conviction = 1.0 + RANK(CORR(c, turn, 40))

    # 6. Tail-Risk Component (Skewness)
    # Penalize negative skewness to avoid 'falling knife' scenarios; 40-bar window for responsiveness
    skew_penalty = RANK(TS_SKEW(ret, 40))

    # 7. Non-Linear Synthesis
    # Use p=1.1 to amplify extremes while maintaining better stability than p=1.25 [rank_ic_dispersion]
    p = 1.1
    sig_val = SIGN(z_value) * SIGNEDPOWER(ABS(z_value), p)
    sig_rsv = SIGN(z_rsv) * SIGNEDPOWER(ABS(z_rsv), p)
    sig_vel = SIGN(z_vel) * SIGNEDPOWER(ABS(z_vel), p)
    
    # Combine signals: (Value + State + Velocity) weighted by participation, filtered by tail risk
    combined_raw = (sig_val + sig_rsv + sig_vel) * pv_conviction - skew_penalty

    # 8. Adaptive Volatility Normalization
    # Use a dynamic denominator to adjust to varying idiosyncratic risk regimes [volatility_normalization]
    # 50-bar std of residuals for risk estimation
    vol_penalty = RANK(TS_STD(resid_ret, 50))
    norm_signal = ZSCORE(combined_raw) / (1.2 + vol_penalty)

    # 9. Final Smoothing and Ranking
    # DECAYLINEAR(3) provides higher responsiveness than previous versions [autocorrelation_bottleneck]
    # This targets the 10-bar horizon more effectively while keeping turnover in check
    return DECAYLINEAR(RANK(norm_signal), 3)