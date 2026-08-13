from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SCALE, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives
    close = panel['close'].unstack('secid')
    close_lag = close.shift(1)
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. VWAP Pressure Signal: Intraday mean reversion
    # Captured as price deviation from VWAP, scaled cross-sectionally
    vwap_pressure = SCALE((close / (vwap + 1e-9)) - 1.0)

    # 2. Overnight Gap Signal: Discontinuous info diffusion
    # Filtered by volume-relative activity to focus on high-conviction overnight moves
    gap = (open_px / close_lag) - 1.0
    vol_rel = SCALE(vol / (TS_MEAN(vol, 60) + 1e-9))
    gap_signal = SCALE(gap * vol_rel)

    # 3. Relative Liquidity Shock: Rolling ZSCORE of daily turnover
    # Replaces static 120-day mean to identify current relative liquidity regimes
    liq_roll_mean = turnover.rolling(60).mean()
    liq_roll_std = turnover.rolling(60).std()
    liq_shock = (turnover - liq_roll_mean) / (liq_roll_std + 1e-9)
    liq_norm = ZSCORE(liq_shock)

    # 4. Signal Synthesis: Combine components with liquidity weight
    # SCALE() ensures balanced contribution; liq_norm prioritizes liquid regimes
    raw_signal = (vwap_pressure + gap_signal) * liq_norm

    # 5. Decay: Faster window of 15 to reduce churn and improve responsiveness
    # Controls signal turnover while maintaining alpha horizon
    decayed_signal = DECAYLINEAR(raw_signal, 15)

    # 6. Final Ranking: Neutralize cross-sectionally
    # ZSCORE(RANK) output is standard for stable beta-neutral projection
    return ZSCORE(RANK(decayed_signal))