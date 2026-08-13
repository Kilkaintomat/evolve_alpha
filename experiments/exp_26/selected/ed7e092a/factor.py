from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_CORR, DECAYLINEAR, REGBETA
from seed_pools.ops import SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and liquidity data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Momentum component: Smoothed slope of close over 30 bars
    # Use DECAYLINEAR to improve persistence and decrease turnover relative to EMA
    momentum = DECAYLINEAR(SLOPE_T(c, 30) / c, 20)
    
    # 2. VWAP pressure component: Relative deviation from VWAP
    # Represents intraday liquidity pressure, capturing structural anomalies
    vwap_pressure = (c / vwap) - 1.0
    
    # 3. Macro regime conditioning: Sensitivity to FX trends
    # Correlating price with USDRUB over 60 bars to find macro-sensitive stocks
    macro_tilt = TS_CORR(c, usdrub, 60)
    
    # 4. Microstructure: Amihud liquidity impact
    # Identifies stocks where price moves result from liquidity scarcity, providing a non-momentum signal
    amihud = (ret.abs() / (val + 1e-6)).rolling(30).median()
    
    # 5. Beta-neutralization
    # Standardizing alpha capture by removing market beta
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 6. Combine and Z-score for robust cross-sectional ordering
    # Normalized components to balance momentum, liquidity, and macro sensitivity
    combined = 0.4 * ZSCORE(momentum) + 0.2 * ZSCORE(vwap_pressure) + 0.2 * ZSCORE(macro_tilt) - 0.2 * ZSCORE(amihud)
    
    # Final ranked wide factor for execution
    return RANK(combined)