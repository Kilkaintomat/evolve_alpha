from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized close-vwap divergence
    # Measures intraday liquidity imbalances; ZSCORE ensures cross-sectional stationarity
    pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 2. Overnight Gap: Captures informational drift
    # Using open/close gap as an additional alpha component
    gap = (o / (prev_c + 1e-9)) - 1.0

    # 3. Volume-weighted trend (20-day)
    # Captures momentum components better than raw return by filtering noise
    vw_trend = ZSCORE(EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9))

    # 4. Macro Regime Gating: Soft regime multiplier based on USDRUB trend
    # Shifted to 30 days to better match decay horizon and capture regime shifts
    fx_trend = (usdrub / usdrub.shift(30) - 1.0)
    regime_mod = np.tanh(10.0 * fx_trend)

    # 5. Liquidity Conviction: Amihud-lite proxy
    # Weights signal strength by turnover stability to avoid high-turnover noise
    liq_conviction = RANK(turnover / (ret.rolling(20).std() + 1e-9))

    # 6. Composite signal generation
    # Integrated gap into the primary signal to diversify alpha sources
    raw_signal = (-pressure + vw_trend + gap) * regime_mod * liq_conviction

    # 7. Final smoothing (20-day EMA)
    # Reduced window to improve reactivity and reduce decay/turnover issues
    smoothed = EMA(raw_signal, 20)

    # Return Z-score to force alignment for projection-based beta-neutral book
    return ZSCORE(smoothed)