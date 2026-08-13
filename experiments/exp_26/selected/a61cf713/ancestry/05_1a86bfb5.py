from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives
    close = panel['close'].unstack('secid')
    close_lag = close.shift(1)
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. VWAP Pressure: Intraday price reversion proxy
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Overnight Gap: Information diffusion with volume intensity
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = gap * vol_rel

    # 3. Structural Volatility: 60-day Parkinson range
    # Provides a risk-adjuster that smooths out transient noise
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean()
    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))

    # 4. Liquidity: 60-day ADV normalized turnover
    # Faster window to capture changing liquidity regimes
    adv_window = TS_MEAN(vol, 60)
    liq_norm = turnover / (adv_window + 1e-6)

    # 5. Macro Filter: USDRUB 60-day trend scaling
    # Modulates exposure based on currency stability
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_mod = 1.0 - RANK(fx_trend.abs())

    # 6. Signal Synthesis: Combine components without saturation
    # Use ZSCORE to preserve granular cross-sectional information
    raw_signal = (vwap_pressure + (0.5 * gap_signal)) * liq_norm * vol_dampener * macro_mod

    # 7. Apply decay: Reduced to 30 days for better responsiveness
    # Improves martin_recency by allowing faster exit from stressed regimes
    decayed_signal = DECAYLINEAR(raw_signal, 30)

    # 8. Final Ranking: Cross-sectional ZSCORE
    return ZSCORE(decayed_signal)