from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives
    ret = panel['ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure Pressure: Divergence of Price from VWAP
    # Captures intraday mean reversion pressure instead of crowded momentum
    pressure = (close - vwap) / (close + 1e-9)
    
    # 2. Institutional Conviction: Liquidity-weighted trend
    # Using a 20d EMA for the trend component makes the signal more sensitive to recent regimes
    # This addresses the poor recency-weighted performance (martin_recency)
    trend = EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9)
    
    # 3. Cross-sectional Volatility Scaling
    # Scales signals by inverse individual stock risk to stabilize the cross-section
    # Using 20d window for recent volatility regime sensitivity
    asset_risk = ret.rolling(20).std()
    risk_gate = 1.0 / (1.0 + asset_risk)
    
    # 4. Signal Synthesis: Combine components with liquidity conviction
    # Rebalance to favor microstructure pressure and trend
    raw_signal = (-RANK(pressure) + RANK(trend)) * risk_gate
    
    # 5. Smoothing: Apply DECAYLINEAR to reduce turnover and increase persistence
    # This 60d decay reduces the signal churn (turnover_ann) which is currently too high
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # 6. Final Normalization
    # ZSCORE keeps the factor cross-sectionally stable for B2 projection
    return ZSCORE(smoothed_signal)