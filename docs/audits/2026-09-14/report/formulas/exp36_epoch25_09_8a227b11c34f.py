from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for wide-format operations
    # Using adj_close for returns and raw close/vwap for levels to ensure consistency
    c = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    lo = panel["low"].unstack("secid")
    h = panel["high"].unstack("secid")

    # 1. Faster Idiosyncratic Return Isolation (Addressing [regresi_window_tuning])
    # Reduced window to 60 bars (~6 trading days) to capture more dynamic local beta
    resid_ret = REGRESI(ret, mkt_ret, 60)

    # 2. Liquidity-Weighted Price Anchor
    # Measures if the current vwap is trading above/below its liquidity-fair price
    # win=20 captures immediate liquidity context (~2 days)
    smooth_val = EMA(val, 20)
    smooth_vol = EMA(vol, 20)
    price_anchor = smooth_val / (smooth_vol + 1e-9)
    price_dev = ZSCORE(vwap - price_anchor)

    # 3. Idiosyncratic Velocity
    # Captures momentum of the market-neutral component smoothed to 10 bars
    idio_velocity = ZSCORE(DELTA(EMA(resid_ret, 10), 10))

    # 4. Stochastic Range Position (RSV)
    # Using 80-bar window (~8 days) for medium-term structural context
    win_slow = 80
    rsv = (c - TS_MIN(lo, win_slow)) / (TS_MAX(h, win_slow) - TS_MIN(lo, win_slow) + 1e-12)
    rsv_signal = ZSCORE(rsv)

    # 5. Tail-Risk Adjustment (Skewness from Parent 2)
    # Penalize assets with negative skewness to avoid crash-prone names
    # Shortened to 60 bars to match the new idiosyncratic isolation window
    skew_penalty = RANK(TS_SKEW(ret, 60))

    # 6. Volume Conviction Mechanism
    # Uses correlation of price and volume to confirm the strength of the move
    # RANK ensures the multiplier is scale-invariant across the universe
    conviction = RANK(CORR(vwap, vol, 20))

    # 7. Non-Linear Residual Reversal (Addressing [residual_mean_reversion])
    # SIGNEDPOWER amplifies high-conviction mean-reversion opportunities
    resid_reversal = ZSCORE(SIGNEDPOWER(EMA(resid_ret, 20), 1.5))

    # 8. Composite Signal Synthesis
    # Combining relative value (price_dev), momentum (velocity), and cycle (rsv)
    # Subtracting skewness and residual reversal, then gated by conviction
    state_signal = price_dev + rsv_signal + idio_velocity - skew_penalty - resid_reversal
    raw_signal = state_signal * (1.0 + conviction)

    # 9. Volatility Normalization
    # Scale by trailing idiosyncratic volatility to stabilize Sharpe/Sortino
    # Use a small constant to prevent division by zero while maintaining signal sensitivity
    vol_scaling = TS_STD(resid_ret, 60) + 1e-6
    norm_signal = raw_signal / vol_scaling

    # 10. Final Smoothing and Output (Addressing [autocorrelation_bottleneck])
    # DECAYLINEAR(3) provides a better balance between noise reduction and responsiveness
    # It significantly reduces the 0.98+ autocorrelation of the parent factor
    final_rank = RANK(norm_signal)
    return DECAYLINEAR(final_rank, 3)