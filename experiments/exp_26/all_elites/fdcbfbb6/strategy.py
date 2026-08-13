from __future__ import annotations
import pandas as pd
from helper import EMA, RANK, TS_STD, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure pressure: Close-to-VWAP divergence
    # Using rank-normalized pressure to stay within [-1, 1] and avoid outlier dominance.
    # This captures short-term liquidity imbalances and mean-reversion tendencies.
    pressure = RANK((c - vwap) / (c + 1e-9))
    
    # 2. Volume-weighted returns as a trend conviction proxy
    # Smoothed to reduce high-frequency noise and prioritize persistent trends.
    vw_ret = EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9)
    
    # 3. Liquidity-sensitivity to capture microstructure friction (Amihud-like)
    # Dividing return by value provides a proxy for market depth impacts.
    price_impact = (ret.abs() / (val + 1e-9)).rolling(20).median()
    
    # 4. Integrate components into a composite factor
    # We use RANK normalization on all components to ensure each contributes 
    # equally to the cross-sectional ordering, reducing style correlation.
    raw_alpha = RANK(vw_ret) - RANK(pressure) - RANK(price_impact)
    
    # 5. Smoothing to manage signal turnover.
    # EMA(span=40) targets the slow-factor regime suitable for the beta-neutral book,
    # reducing signaling churn while maintaining predictive information.
    smoothed_alpha = EMA(raw_alpha, span=40)
    
    # 6. Final RANK ensures stationarity and uniform distribution across the universe,
    # which helps the beta-neutral book optimization process converge more effectively.
    return RANK(smoothed_alpha)