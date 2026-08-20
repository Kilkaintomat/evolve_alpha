from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary raw series for microstructure analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Intraday execution drift: captures institutional buying pressure or exhaustion
    intraday_drift = (c / o) - 1.0
    
    # 2. VWAP deviation: measures price pressure relative to the volume-weighted average
    # High positive deviation suggests exhaustion or overextension
    vwap_dev = (c / (vwap + 1e-9)) - 1.0

    # 3. Combine signals: integrate drift and VWAP to identify execution anomalies
    # Using a 5-day EMA for volume-weighting to normalize significance
    v_weight = EMA(v, 5)
    raw_signal = (RANK(-vwap_dev) + RANK(intraday_drift)) * RANK(v_weight)

    # 4. Apply a shorter decay window (5-bar) to increase responsiveness to micro-anomalies
    # compared to the previous 20-bar window which created excessive persistence
    final_factor = DECAYLINEAR(raw_signal, 5)

    # 5. Return cross-sectional rank for final position sizing
    return RANK(final_factor)