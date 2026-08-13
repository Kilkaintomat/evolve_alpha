from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, RANK, TS_STD, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure signal: VWAP pressure
    # Measures price deviation from the volume-weighted average; normalized by 20-day volatility
    vol_norm = TS_STD(close, 20) + 1e-9
    vwap_pressure = ((close / vwap) - 1) / vol_norm
    
    # 2. Structural inefficiency: Overnight gap mean reversion
    # Captures sentiment-driven gaps, conditioned on recent market trends (mkt_ret)
    # sign(EMA(mkt_ret, 20)) captures the prevailing market regime for conditioning
    regime_trend = EMA(mkt_ret, 20)
    gap = ((open_price / SHIFT(close, 1)) - 1) * (-1 * regime_trend.apply(lambda x: x.apply(lambda y: 1 if y > 0 else -1)))
    
    # 3. Non-linear synthesis
    # Combine microstructure and conditioned gap
    raw_signal = vwap_pressure + gap
    
    # 4. Smoothing for persistence
    # 60-bar EMA reduces noise and turnover costs compared to 40-bar
    smoothed = EMA(raw_signal, 60)
    
    # 5. Cross-sectional normalization
    # ZSCORE ensures stable ranking for the beta-neutral projection
    return ZSCORE(smoothed)