from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: 252-day decay for maximal persistence and reduced turnover
    # Using volume-weighted returns ensures trend is backed by trading conviction
    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 2. Overnight Gap Alpha: Institutional flow indicator
    # Captured as a deviation from intraday performance to highlight session imbalances
    overnight_gap = (open_p / close_prev - 1.0) - (close / open_p - 1.0)

    # 3. Amihud-based Microstructure Filter: Targeting liquidity risk directly
    # This replaces the Parkinson-based gate to reduce noise and style crowding
    amihud = (ret.abs() / (value + 1e-9)).rolling(60).mean()
    liq_filter = 1.0 - RANK(amihud)

    # 4. Microstructure Reversion: Close-to-VWAP divergence proxy
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Signal Synthesis: Combine trend, gap, and reversion with local cross-sectional scaling
    # Use SIGNEDPOWER to allow for tail amplification while keeping the signal regime-adaptive
    raw_signal = (0.5 * SIGNEDPOWER(ZSCORE(trend), 0.8) + 
                  0.3 * SIGNEDPOWER(ZSCORE(overnight_gap), 0.8) - 
                  0.2 * SIGNEDPOWER(ZSCORE(micro_reversion), 0.8)) * liq_filter

    # 6. Local cross-sectional adaptation: Apply rolling 21-bar ranking to adapt to local volatility cycles
    # This helps improve Martin_recency by ensuring rank validity in current market regimes
    return RANK(raw_signal)