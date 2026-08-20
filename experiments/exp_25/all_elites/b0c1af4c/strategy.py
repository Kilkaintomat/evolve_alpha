from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core pricing and turnover for liquidity and vol metrics
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Parkinson Volatility: Capture range-based intraday noise
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    # Normalize by 252-day quantile to keep vol risk regimes comparable across time
    vol_regime = TS_RANK(parkinson_vol, 252)
    
    # 2. Amihud Proxy: Baseline daily illiquidity (abs(ret)/volume)
    # Use longer EMA (126) to reduce signal churn as suggested by lineage stats
    amihud = EMA(abs(ret) / (turnover + 1e-9), 126)
    
    # 3. Corwin-Schultz Spread proxy: Captures microstructure friction
    spread = EMA(np.log(h / l), 126)
    
    # 4. Integrate signals: Combine frictions normalized by regime-adjusted volatility
    # The inverse relationship between liquidity and vol captures the 'liquidity premium'
    micro_signal = (amihud + spread) / (vol_regime + 0.1)
    
    # 5. Final cross-sectional ranking to ensure robustness and long-only book suitability
    # RANK ensures we extract the relative anomaly cross-sectionally without absolute scale issues
    return RANK(micro_signal)