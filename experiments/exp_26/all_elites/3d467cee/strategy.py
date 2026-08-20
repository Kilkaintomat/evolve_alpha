from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, SHIFT, TS_STD, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core features for vectorized processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Intraday pressure divergence from VWAP
    # Captured as price deviation from volume-weighted fair value
    pressure = (close - vwap) / (close + 1e-12)

    # 2. Liquidity shock adjustment: abnormal turnover relative to 60d mean
    # Scaling by recent turnover volatility helps detect conviction in liquidity
    avg_vol = TS_SUM(vol, 60) / 60
    abnormal_vol = vol / (avg_vol + 1e-12)
    
    # 3. Volatility-adjusted Momentum
    # Normalize return by 60d volatility to stabilize cross-sectional rank
    # and reduce sensitivity to high-drawdown regimes as per insights
    vol_adj_mom = ret / (TS_STD(ret, 60) + 1e-12)
    
    # 4. Composite signal with liquidity conditioning
    # Combine pressure (mean reversion) and volatility-adjusted momentum (trend)
    # We weight the components to capture both short-term microstructure noise and longer-term trends
    raw_alpha = (-ZSCORE(pressure) + ZSCORE(vol_adj_mom)) * abnormal_vol
    
    # 5. Long-window smoothing (120 bars) to meet <10x turnover target
    # Increasing EMA span to 120 directly targets the high turnover regularizer observed in lineage
    smoothed = EMA(raw_alpha, 120)
    
    # 6. Final standardized cross-sectional ranking
    # Standardizing output ensures consistent cross-sectional signal strength
    return ZSCORE(smoothed)