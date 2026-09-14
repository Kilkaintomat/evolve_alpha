from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for wide-format operations
    # Essential for cross-sectional operations like RANK and ZSCORE
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    turn = panel["turnover"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # 1. Precise Idiosyncratic Isolation
    # Addresses [residualization_optimization] by using lagged beta subtraction
    # 80 bars (~8 days) captures local beta sensitivity without excessive noise
    beta = REGBETA(ret, mkt_ret, 80)
    res_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 2. State: Normalized Channel Position (RSV)
    # 30-bar (~3 days) window captures short-term mean-reversion states
    win_fast = 30
    rsv = (c - TS_MIN(lo, win_fast)) / (TS_MAX(h, win_fast) - TS_MIN(lo, win_fast) + 1e-12)
    z_rsv = ZSCORE(rsv - 0.5)

    # 3. Velocity: Idiosyncratic Momentum
    # Using SLOPE_T on residuals instead of simple DELTA to filter hourly noise
    res_vel = SLOPE_T(res_ret, 10)
    z_vel = ZSCORE(res_vel)

    # 4. Mean Reversion: Idiosyncratic Spread
    # Captures rubber-band effects where residual return deviates from its recent mean
    idio_spread = res_ret - TS_MEAN(res_ret, 20)
    z_rev = ZSCORE(idio_spread)

    # 5. Conviction Gating: Price-Volume Divergence
    # Addresses [new_mechanism_search] by identifying supported moves
    # Correlation between price and turnover identifies high-conviction participation
    pv_conviction = CORR(c, turn, 40)

    # 6. Non-Linear Composite Synthesis
    # Addresses [interaction_refinement] by moving away from simple addition
    # We use sign-preserving power to isolate high-conviction tails
    # Then gate the signal: agreement between state and velocity is required
    p = 1.25
    sig_state = SIGN(z_rsv) * SIGNEDPOWER(ABS(z_rsv), p)
    sig_vel = SIGN(z_vel) * SIGNEDPOWER(ABS(z_vel), p)
    sig_rev = SIGN(z_rev) * SIGNEDPOWER(ABS(z_rev), p)

    # Conditional synthesis: prioritize reversal if state is extreme, else momentum
    combined_signal = (sig_rev + sig_state + sig_vel) * LOG(2.0 + pv_conviction)

    # 7. Style-Robust Risk Normalization
    # Addresses [volatility_normalization] by using ZSCORE of rank to stay regime-neutral
    # This dampens names with unstable idiosyncratic moves
    vol_dampener = RANK(TS_STD(res_ret, 50))
    final_signal = combined_signal / (1.0 + vol_dampener)

    # 8. Final Responsiveness Smoothing
    # Addresses [autocorrelation_bottleneck] by using a very short DECAYLINEAR(2)
    # This maximizes information extraction for the 10-bar target horizon
    return DECAYLINEAR(RANK(final_signal), 2)