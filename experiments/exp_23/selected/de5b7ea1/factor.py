from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK, EMA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base input fields; use adjusted close for return continuity
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    h = panel['high'].unstack('secid')

    # 1. Microstructure component: Overnight gap (Open/Close ratio)
    gap = (o / c.shift(1)) - 1
    
    # 2. Flow pressure: Price deviation from VWAP as accumulation proxy
    flow_pressure = (c / vwap) - 1
    
    # 3. Path quality: Distance to 252-day high to capture trend persistence
    # Helps filter out noisy short-term reversals
    high_dist = (adj_c / (TS_MAX(h, 252) + 1e-9)) - 1
    
    # 4. Combine signals and apply 180-day decay to improve turnover regularizer
    # Longer decay reduces churn (factor_autocorr_raw) to improve net fitness
    raw_signal = DECAYLINEAR(flow_pressure + gap + 0.5 * high_dist, 180)
    
    # 5. Volatility-scaling: Dampen signals in high-volatility regimes using 60-day std
    vol_scale = TS_STD(ret, 60)
    scaled_signal = raw_signal / (vol_scale + 1e-6)
    
    # 6. Liquidity normalization: Use relative turnover strength to focus on liquid names
    # This replaces the brittle turnover/EMA(turnover) ratio
    liq_norm = vol / (EMA(vol, 60) + 1e-6)
    final_signal = scaled_signal * liq_norm
    
    # 7. Final cross-sectional ranking
    return RANK(final_signal)