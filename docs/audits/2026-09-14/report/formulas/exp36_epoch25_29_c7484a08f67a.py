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
    turn = panel["turnover"].unstack("secid")

    # 1. Robust Idiosyncratic Isolation
    # 80-bar window (~8 days) for stable beta estimation in MOEX hourly grid
    beta = REGBETA(ret, mkt_ret, 80)
    resid_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 2. Dynamic Liquidity-Fair Price Deviation (Value Component)
    # win=20 (~2 days) provides responsive local valuation anchor
    smooth_val = EMA(val, 20)
    smooth_vol = EMA(vol, 20)
    price_anchor = smooth_val / (smooth_vol + 1e-9)
    z_price = ZSCORE(vwap - price_anchor)

    # 3. Short-Term Stochastic Position (State Component)
    # 30-bar (~3 days) window captures immediate mean-reversion opportunities
    win_fast = 30
    rsv = (c - TS_MIN(lo, win_fast)) / (TS_MAX(h, win_fast) - TS_MIN(lo, win_fast) + 1e-12)
    z_rsv = ZSCORE(rsv - 0.5)

    # 4. Idiosyncratic Velocity (Trend Component)
    # 15-bar slope captures the immediate trend while filtering micro-noise
    z_vel = ZSCORE(SLOPE_T(resid_ret, 15))

    # 5. Non-Linear Rank-Based Conviction Gating
    # RANKing the correlation makes the gate robust to extreme outliers [non_linear_gating]
    conviction = RANK(CORR(c, turn, 40))

    # 6. Tail-Risk Adjustment (Skewness)
    # Penalize assets with negative skewness using a 60-bar window to capture asymmetry
    skew_penalty = RANK(TS_SKEW(ret, 60))

    # 7. Asymmetric Interaction Refinement
    # Higher power for RSV (1.3) to capture extreme mean-reversion [interaction_refinement]
    sig_price = SIGN(z_price) * SIGNEDPOWER(ABS(z_price), 1.25)
    sig_rsv = SIGN(z_rsv) * SIGNEDPOWER(ABS(z_rsv), 1.3)
    sig_vel = SIGN(z_vel) * SIGNEDPOWER(ABS(z_vel), 1.1)
    
    # Combine components and gate with conviction
    combined_raw = (sig_price + sig_rsv + sig_vel) * (1.0 + conviction) - skew_penalty

    # 8. Adaptive Volatility Normalization
    # Use a dynamic denominator to adapt to changing volatility regimes [volatility_normalization]
    vol_penalty = RANK(TS_STD(resid_ret, 60))
    norm_signal = ZSCORE(combined_raw) / (1.0 + TS_MEAN(vol_penalty, 20))

    # 9. Final Smoothing and Ranking
    # EMA(3) provides faster responsiveness than DECAYLINEAR(4) [autocorrelation_bottleneck]
    return RANK(EMA(norm_signal, 3))