from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for wide-format operations across the cross-section
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    turn = panel["turnover"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # 1. Faster Idiosyncratic Isolation
    # Shortening window to 40 bars (~4 days) to capture reactive local beta regimes
    # Lagging beta by 1 bar to ensure strict causality
    beta = REGBETA(ret, mkt_ret, 40)
    res_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 2. Unified Horizon (20-bar) Component Construction
    # win_cycle (20 bars = 2 days) aligns state, velocity and reversion mechanisms
    win_cycle = 20
    
    # State: Stochastic Range Position (RSV)
    rsv = (c - TS_MIN(lo, win_cycle)) / (TS_MAX(h, win_cycle) - TS_MIN(lo, win_cycle) + 1e-12)
    z_state = ZSCORE(rsv - 0.5)

    # Velocity: Linear Slope of Residuals
    # SLOPE_T provides a cleaner trend signal than simple DELTA by filtering hourly noise
    z_vel = ZSCORE(SLOPE_T(res_ret, win_cycle))

    # Reversion: Deviation from Local Residual Mean
    z_rev = ZSCORE(res_ret - TS_MEAN(res_ret, win_cycle))

    # 3. Conviction Gating: Price-Turnover Correlation
    # Measures if moves are supported by liquidity participation
    pv_conviction = CORR(c, turn, 20)
    conviction_gate = LOG(2.0 + pv_conviction)

    # 4. Non-Linear Composite Synthesis
    # We use a mix of additive and product-based interaction to ensure alignment
    # The logic targets momentum (z_vel) supported by state (z_state) plus reversion tails
    p = 1.25
    sig_trend = SIGN(z_vel) * SIGNEDPOWER(ABS(z_vel), p)
    sig_state = SIGN(z_state) * SIGNEDPOWER(ABS(z_state), p)
    sig_rev = SIGN(z_rev) * SIGNEDPOWER(ABS(z_rev), p)
    
    # Interaction: Combine trend and state multiplicatively to ensure agreement, then add reversion
    # This isolates high-conviction breakouts/breakdowns
    combined_raw = (sig_trend + sig_state + sig_rev) * conviction_gate

    # 5. Non-Linear Volatility Normalization
    # Uses SIGNEDPOWER(1.5) on RANK to penalize high-volatility names more aggressively
    # This addresses [volatility_normalization] by dampening the signal in tail regimes
    vol_penalty = SIGNEDPOWER(RANK(TS_STD(res_ret, 50)), 1.5)
    norm_signal = combined_raw / (1.2 + vol_penalty)

    # 6. Final Responsive Smoothing
    # Using DECAYLINEAR(4) to balance the 1.0 vs 10.0 decay horizon trade-off
    # Higher responsiveness (short window) usually benefits the 10-bar MOEX target
    final_rank = RANK(norm_signal)
    return DECAYLINEAR(final_rank, 4)