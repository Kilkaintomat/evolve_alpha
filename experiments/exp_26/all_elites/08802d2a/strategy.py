from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    ret = panel['ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure Pressure: Divergence of Price from VWAP
    # Captures intraday mean reversion pressure instead of crowded momentum
    pressure = (close - vwap) / (close + 1e-9)
    
    # 2. Institutional Conviction: Liquidity-weighted trend
    # Higher span (60d) reduces turnover and increases signal persistence
    trend = EMA(ret * vol, 60) / (EMA(vol, 60) + 1e-9)
    
    # 3. Cross-sectional Volatility Scaling
    # Scales signals by inverse individual stock risk to stabilize the cross-section
    # Using 20d window for recent volatility regime sensitivity
    asset_risk = ret.rolling(20).std()
    risk_gate = 1.0 / (1.0 + asset_risk)
    
    # 4. Signal Synthesis: Combine components with liquidity conviction
    # Rebalance to favor microstructure pressure and trend
    raw_signal = (-RANK(pressure) + RANK(trend)) * risk_gate
    
    # 5. Final Normalization
    # ZSCORE keeps the factor cross-sectionally stable for B2 projection
    return ZSCORE(raw_signal)