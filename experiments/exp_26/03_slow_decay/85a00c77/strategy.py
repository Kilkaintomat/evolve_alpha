from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_CORR, DECAYLINEAR
from seed_pools.ops import SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for vectorized cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Momentum: Use DECAYLINEAR for slower, persistent signals to reduce turnover
    # Slope over 30 bars provides a stable momentum proxy
    momentum = DECAYLINEAR(SLOPE_T(c, 30) / c, 30)
    
    # 2. VWAP pressure component: Intraday liquidity pressure
    # Captures structural anomalies in price relative to trade-weighted average
    vwap_pressure = (c / vwap) - 1.0
    
    # 3. Abnormal volume: Capture institutional conviction
    # volume / EMA(volume, 60) identifies non-standard trading activity
    abnormal_vol = vol / EMA(vol, 60)
    
    # 4. Liquidity proxy: Amihud-style measure (abs_ret / value) for price impact
    # Low price impact indicates higher ease of execution and lower liquidity risk
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    
    # 5. Macro regime: Sensitivity to FX trends (USDRUB)
    macro_tilt = TS_CORR(c, usdrub, 60)
    
    # 6. Combine weighted components into a single robust signal
    # Weightings adjusted to favor momentum stability while adding liquidity/volume diversity
    raw_signal = (0.4 * ZSCORE(momentum)) + \
                 (0.2 * ZSCORE(vwap_pressure)) + \
                 (0.2 * ZSCORE(abnormal_vol)) + \
                 (0.2 * ZSCORE(macro_tilt / (amihud + 1e-6)))
    
    # Return the ranked wide factor for stable cross-sectional ordering
    return RANK(raw_signal)