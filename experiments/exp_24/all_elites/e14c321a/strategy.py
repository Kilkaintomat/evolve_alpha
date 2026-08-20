from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, RANK, TS_STD, REGBETA
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Volume momentum: rank-based to eliminate extreme value sensitivity
    # Captures relative volume growth rather than raw delta
    dv = volume - SHIFT(volume, 1)
    vol_signal = RANK(dv)
    
    # Price pressure proxy: normalized close vs vwap
    # Using rank to keep signal within [-1, 1] range for stability
    pressure = RANK(close / (vwap + 1e-6) - 1.0)
    
    # Macro regime: USDRUB trend as a conditioning factor
    # Captures potential FX-driven market drifts
    rub_trend = (usdrub / SHIFT(usdrub, 20) - 1.0)
    
    # Combine into raw signal, then apply beta-neutral residualization
    # Interaction term combines volume pressure, price pressure, and macro drift
    raw_factor = vol_signal * pressure * rub_trend
    
    # Beta-neutrality: essential for isolating idiosyncratic alpha from index exposure
    beta = REGBETA(raw_factor, mkt_ret, 252)
    factor_res = raw_factor - beta.shift(1) * mkt_ret
    
    # Dual-stage smoothing: Rank then EMA to ensure low turnover
    # 60-bar EMA provides sufficient persistence to meet the <10x signal turnover target
    ranked = RANK(factor_res)
    return EMA(ranked, 60)