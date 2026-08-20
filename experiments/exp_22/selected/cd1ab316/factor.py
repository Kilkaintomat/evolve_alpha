from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adj_close for return consistency to avoid price gap noise from corporate actions
    c = panel['adj_close'].unstack('secid')
    prev_c = c.shift(1)
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Momentum: 30-bar trend speed
    trend = SLOPE_T(c, 30)
    
    # 2. Overnight gap to capture microstructure-driven information
    gap = (o - prev_c) / prev_c.replace(0.0, np.nan)
    
    # 3. Conviction: Rank of abnormal volume for relative institutional signal
    v_ema = EMA(v, 60)
    abnormal_v = RANK(v / v_ema.replace(0.0, np.nan))
    
    # 4. Microstructure: Decay-weighted Parkinson range proxy for volatility
    # EMA improves responsiveness to recent regime-specific noise compared to simple mean
    range_vol = EMA(h / l.replace(0.0, np.nan), 20)
    
    # 5. Composite signal combining trend strength, microstructure conviction, and overnight behavior
    # Multiply trend by conviction; penalize by decay-weighted volatility to avoid noisy trends
    raw_signal = (trend * abnormal_v + RANK(gap)) / (RANK(range_vol) + 1e-6)
    
    # Return ranked signal to maintain stable cross-sectional cross-comparison
    return RANK(raw_signal)