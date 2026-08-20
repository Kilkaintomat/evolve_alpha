from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, CORR, EMA, TS_RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components for vectorized cross-sectional manipulation
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    r = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    c_prev = c.shift(1)
    
    # 1. Price action decomposition into overnight (gap) and intraday trends
    # Preserves discrete microstructural information from distinct trading phases
    gap = np.log(o / c_prev)
    intraday = np.log(c / o)
    
    # 2. Microstructure Conviction: rolling 60-day volume-return correlation
    # Used to capture liquidity-synchronized momentum
    conviction = CORR(r, v, 60)
    
    # 3. Amihud-based Liquidity Filter: Amihud(t) = |ret| / value_turnover
    # Low liquidity-impact suggests higher confidence for trades
    amihud = (r.abs() / (val + 1e-9)).rolling(60).median()
    liquidity_gate = 1.0 / (1.0 + amihud)
    
    # 4. Volatility Normalization
    # Use rank-based scaling to suppress noisy outliers without losing signal amplitude
    vol_damp = TS_RANK(TS_STD(r, 60), 60)
    
    # 5. Composite Mechanism: Blending gap/intraday momentum with conviction gates
    # EMA(60) ensures long-term trend persistence to minimize rank churn
    trend = EMA(0.4 * gap + 0.6 * intraday, 60)
    
    # Combine the trend signal with conviction, liquidity gate, and vol-damping
    combined = (trend * conviction * liquidity_gate) / (vol_damp + 0.1)
    
    # 6. Final cross-sectional ZSCORE to standardize the signal
    # Only one normalization step is used to preserve the signal's intrinsic intensity
    return ZSCORE(combined)