from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    close_lag = close.shift(1)
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid') # Contextual FX data

    # 1. VWAP Pressure Signal: Capture intraday mean reversion potential
    # Deviation from volume-weighted fair value indicates short-term exhaustion
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Overnight Gap Signal: Information diffusion discontinuity
    # Scaled by volume-relative activity to focus on high-conviction overnight moves
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = gap * vol_rel

    # 3. Macro-Conditioned Tilt: USDRUB regime sensitivity
    # Identifying names that respond to currency-risk shocks provides structural alpha
    macro_tilt = TS_CORR(ret, usdrub, 60)

    # 4. Relative Liquidity Shock: Identify current liquidity regimes
    # Focus on names that deviate from their recent liquidity norm
    liq_roll_mean = turnover.rolling(60).mean()
    liq_roll_std = turnover.rolling(60).std()
    liq_shock = (turnover - liq_roll_mean) / (liq_roll_std + 1e-9)

    # 5. Signal Synthesis: Combine microstructure, gap, and macro regimes
    # Preserve raw alpha magnitude without manual ZSCORE/RANK before the final output
    raw_signal = (vwap_pressure + gap_signal) * liq_shock * (1.0 + macro_tilt)

    # 6. Smoothing: Increase decay window to 120 bars to improve persistence
    # DECAYLINEAR provides a smoother response than simple moving averages
    smoothed_signal = DECAYLINEAR(raw_signal, 120)

    # 7. Final cross-sectional ranking
    # The harness expects a ranked matrix for robust beta-neutral book construction
    return RANK(smoothed_signal)