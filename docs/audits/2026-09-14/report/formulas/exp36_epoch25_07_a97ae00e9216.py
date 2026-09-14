from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstacking raw data into wide format (begin x secid)
    # c, val, vol, and turnover are essential for ruble-liquidity anchors
    c = panel["close"].unstack("secid")
    val = panel["value"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    turn = panel["turnover"].unstack("secid")

    # 2. Faster Causal Idiosyncratic Isolation
    # Reduced window to 30 bars (~3 days) to capture hourly regime shifts [window_tuning]
    # SHIFT(1) is strictly required to prevent look-ahead bias
    beta_30 = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - SHIFT(beta_30, 1) * mkt_ret

    # 3. Component A: Liquidity-Fair Value Reversion
    # Using WMA_CN(20) to reduce the autocorrelation bottleneck of slow EMAs [strategy_mutation]
    # Measures if the current close is deviating from ruble-weighted fair value
    smooth_val = WMA_CN(val, 20)
    smooth_vol = WMA_CN(vol, 20)
    price_anchor = smooth_val / (smooth_vol + 1e-12)
    z_value = ZSCORE(LOG(price_anchor / (c + 1e-12)))

    # 4. Component B: Session-Edge Reversal
    # 10 bars (1 trading day) captures the mean-reversion of overnight/opening gaps
    z_gap = ZSCORE(LOG(SHIFT(c, 10) / (c + 1e-12)))

    # 5. Component C: Stochastic Position (20-bar)
    # Identifies exhaustion in the local price channel
    rsv = (c - TS_MIN(lo, 20)) / (TS_MAX(h, 20) - TS_MIN(lo, 20) + 1e-12)
    z_stoch = ZSCORE(rsv - 0.5)

    # 6. Component D: Idiosyncratic Velocity
    # SLOPE_T over 15 bars captures the residual directional thrust
    z_vel = ZSCORE(SLOPE_T(res_ret, 15))

    # 7. Non-Linear Synthesis with moderate amplification
    # Using p=1.2 to favor tail events without excessive turnover spike
    p = 1.2
    base_signal = (SIGN(z_value) * SIGNEDPOWER(ABS(z_value), p) +
                   SIGN(z_gap) * SIGNEDPOWER(ABS(z_gap), p) +
                   SIGN(z_stoch) * SIGNEDPOWER(ABS(z_stoch), p) +
                   SIGN(z_vel) * SIGNEDPOWER(ABS(z_vel), p))

    # 8. Conviction Gating: Volume & Turnover Confirmation
    # Uses the correlation between price and turnover to identify liquid participation
    # A RANK-based conviction is more robust than raw correlation values
    conviction = 1.0 + RANK(CORR(c, turn, 30))

    # 9. Risk Normalization & Skew Filter
    # Cross-sectional RANK of volatility handles relative risk better than TS_RANK [volatility_scaling]
    # 40-bar std captures the relevant hourly risk horizon
    vol_penalty = RANK(TS_STD(res_ret, 40))
    skew_penalty = RANK(TS_SKEW(res_ret, 60))

    # 10. Final Combination
    # Signal is gated by conviction, dampened by volatility, and shifted by skew
    raw_signal = (base_signal * conviction) / (1.5 + vol_penalty)
    final_factor = ZSCORE(raw_signal) - 0.25 * skew_penalty

    # 11. Final Responsive Ranking
    # DECAYLINEAR(5) provides a balance between 10-bar horizon and turnover control
    return DECAYLINEAR(RANK(final_factor), 5)