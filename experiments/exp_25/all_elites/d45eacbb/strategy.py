from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack market data for microstructure and macro-conditioning
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Volatility-weighted Macro Regime
    # Use SIGN of USDRUB drift normalized by 60-bar volatility to reduce noise sensitivity
    drift = usdrub - usdrub.shift(60)
    regime_vol = (high - low).rolling(60).std() + 1e-9
    macro_regime = SIGN(drift / regime_vol)
    
    # 2. Institutional Flow Metric
    # Use 120-bar EMA for volume shock to ensure stability and reduce turnover penalty
    avg_val = val.ewm(span=120, adjust=False).mean()
    vol_shock = val / (avg_val + 1e-9)
    
    # 3. Amihud Liquidity Filter
    # Calculate impact cost proxy to filter out high-vol/low-liquid names
    amihud = (abs(ret) / (val + 1e-9)).rolling(60).mean()
    
    # 4. Integrate signals: Volume intent * Regime bias - Illiquidity cost
    # Combine to isolate institutional flow vs market impact costs
    raw_alpha = (vol_shock * macro_regime) - (RANK(amihud) * 0.5)
    
    # 5. Persistence Enhancement
    # Increase decay window to 120 to prioritize stability and long-term alpha
    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)
    
    # Final cross-sectional ranking ensures robustness
    return RANK(smoothed_alpha)