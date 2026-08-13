from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, TS_CORR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for daily processing
    close = panel['close'].unstack('secid')
    close_lag = close.shift(1)
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP pressure (mean-reversion)
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Overnight Gap: Information diffusion with volume-relative conviction
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = gap * vol_rel

    # 3. Dynamic Macro: USDRUB correlation signed by the recent trend
    # Captures regime-specific sensitivity to currency shocks
    usdrub_momentum = SIGN(usdrub.rolling(20).mean() - usdrub.shift(20).rolling(20).mean())
    macro_tilt = TS_CORR(ret, usdrub, 60) * usdrub_momentum

    # 4. Liquidity: Turnover shock (Z-score approach)
    # Normalizes turnover to identify regime-local liquidity anomalies
    liq_roll_mean = turnover.rolling(60).mean()
    liq_roll_std = turnover.rolling(60).std()
    liq_shock = (turnover - liq_roll_mean) / (liq_roll_std + 1e-9)

    # 5. Synthesis with Volatility Filter
    # TS_STD filters out high-volatility noisy names to boost Sharpe
    vol_filter = 1.0 / (1.0 + TS_STD(ret, 20))
    raw_signal = (vwap_pressure + gap_signal) * liq_shock * (1.0 + macro_tilt) * vol_filter

    # 6. Smoothing: Persistence established via DECAYLINEAR to reduce turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 120)

    # Return RANK to satisfy beta-neutral book constraints
    return RANK(smoothed_signal)