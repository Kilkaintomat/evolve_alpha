from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized close-vwap divergence
    # Measures intraday liquidity imbalances; ZSCORE ensures cross-sectional stationarity
    pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 2. Volume-weighted trend (20-day)
    # Captures momentum components better than raw return by filtering noise
    vw_trend = ZSCORE(EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9))

    # 3. Macro Regime Gating: Soft regime multiplier based on USDRUB trend
    # Using tanh ensures smooth signal modulation rather than binary flips
    fx_trend = (usdrub / usdrub.shift(60) - 1.0)
    regime_mod = np.tanh(10.0 * fx_trend)

    # 4. Liquidity Conviction: Amihud-lite proxy
    # Weights signal strength by local liquidity stability to avoid high-turnover noise
    liq_conviction = RANK(turnover / (ret.rolling(20).std() + 1e-9))

    # 5. Composite signal generation
    # Combining components with regime-aware multiplier and liquidity conviction
    raw_signal = (-pressure + vw_trend) * regime_mod * liq_conviction

    # 6. Final smoothing (40-day EMA)
    # Sufficient window to combat high turnover and signal decay
    smoothed = EMA(raw_signal, 40)

    # Return Z-score to force alignment for projection-based beta-neutral book
    return ZSCORE(smoothed)