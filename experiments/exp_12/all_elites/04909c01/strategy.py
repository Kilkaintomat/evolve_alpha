from __future__ import annotations

import pandas as pd
import numpy as np

from helper import EMA, RANK, ZSCORE, REGBETA, TS_RANK, TS_MEAN, SHIFT, SIGN, TS_STD, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw matrices
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    close_p = panel["close"].unstack("secid")
    open_p = panel["open"].unstack("secid")
    value = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # 2. Extract idiosyncratic returns via 252-day beta-residualization
    beta = REGBETA(ret, mkt_ret, 252)
    beta_shifted = beta.shift(1)
    resid_ret = ret - beta_shifted * mkt_ret

    # 3. Dynamic Amihud-style Illiquidity (daily absolute return divided by ruble value traded)
    # We add a small constant to value to avoid division by zero
    raw_illiquidity = resid_ret.abs() / value.where(value > 100000.0, 100000.0)
    # Convert to standard cross-sectional ranks
    illiquidity_rank = RANK(raw_illiquidity)

    # 4. Overnight vs Intraday Return Divergence
    # Measures the gap open compared to prior close relative to the intraday close-to-open movement
    prev_close = SHIFT(close_p, 1)
    overnight_gap = open_p / prev_close.where(prev_close > 0) - 1.0
    intraday_return = close_p / open_p.where(open_p > 0) - 1.0
    divergence = overnight_gap - intraday_return
    smoothed_div = RANK(TS_MEAN(divergence, 21))

    # 5. Multi-horizon Volume-weighted Price Divergence
    # Measures price trend scaled by Amihud illiquidity to capture order-flow pressure
    blend = None
    horizons = (40, 60, 90, 120, 180)

    for lag in horizons:
        # Smooth volume and illiquidity over the horizon
        volume_ma = TS_MEAN(volume, lag)
        illiquidity_ma = TS_MEAN(illiquidity_rank, lag)
        
        # Normalized trend-deviation of idiosyncratic volume
        vol_surge = volume / volume_ma.where(volume_ma > 0)
        vol_surge_rank = TS_RANK(vol_surge, lag)
        
        # Interaction signal: illiquidity-weighted trading volume surge
        conditioned_trend = vol_surge_rank * illiquidity_ma * smoothed_div
        sig_ranked = RANK(conditioned_trend)
        
        # Accumulate scores across horizons
        blend = sig_ranked if blend is None else blend + sig_ranked

    # 6. Average score across horizons
    avg_signal = blend / float(len(horizons))

    # 7. Double-stage smoothing to suppress high-frequency noise and control turnover costs
    smoothed_intermediate = EMA(avg_signal, 35)
    final_smoothed = EMA(smoothed_intermediate, 21)

    # Return the clean cross-sectional ranking
    return RANK(final_smoothed)