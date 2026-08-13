from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for computation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure Signal: Volume-weighted VWAP-close divergence
    # Measures price pressure relative to the volume-weighted average price. 
    # Normalization prevents scaling issues across different price regimes.
    pressure = (vwap - c) / (c + 1e-9)
    
    # 2. Mean-Reversion Component: 5-day Return Rank
    # Captures short-term reversal tendencies; rank ensures stable cross-sectional distribution.
    reversal = RANK(ret.rolling(5).sum())
    
    # 3. Liquidity Weighting
    # Dampen the signal for low-liquidity assets to reduce impact of slippage.
    liq_weight = ZSCORE(np.log1p(vol.rolling(20).median()))
    
    # 4. Combine signals
    # The interaction between price pressure and short-term momentum/reversal 
    # creates a predictive anomaly robust to market volatility.
    raw_alpha = pressure * reversal * liq_weight
    
    # 5. Persistence Enforcement
    # EMA is used over DECAYLINEAR for better stability in multi-regime environments.
    # A window of 20 balances signal lag against turnover costs.
    smoothed_alpha = EMA(raw_alpha, 20)
    
    # 6. Final cross-sectional ranking
    # Standardizes the output for the long-only book simulation.
    return RANK(smoothed_alpha)