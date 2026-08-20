from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_CORR, DECAYLINEAR, SLOPE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for vectorized cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Momentum: Use DECAYLINEAR to prioritize recent trends while maintaining stability
    momentum = DECAYLINEAR(SLOPE_T(c, 30) / c, 30)
    
    # 2. VWAP pressure: Intraday liquidity pressure smoothed to reduce noise
    # 5-day EMA suppresses transient cross-sectional churn
    vwap_pressure = EMA((c / (vwap + 1e-6)) - 1.0, 5)
    
    # 3. Abnormal volume: Capture institutional conviction
    abnormal_vol = vol / EMA(vol, 60)
    
    # 4. Volatility regime: Parkinson volatility estimator for risk-scaling
    # Quantifies daily price range to dampen signals when market noise is high
    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + parkinson_vol)
    
    # 5. Liquidity proxy: Median Amihud for price impact assessment
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    
    # 6. Macro regime: Correlation with USDRUB, decoupled for independent scaling
    macro_tilt = TS_CORR(c, usdrub, 60)
    
    # 7. Composite Factor Synthesis: Weighted ensemble with volatility-based scaling
    # Components are Z-scored to ensure consistent influence across the cross-section
    raw_signal = vol_dampener * (
        (0.4 * ZSCORE(momentum)) +
        (0.2 * ZSCORE(vwap_pressure)) +
        (0.2 * ZSCORE(abnormal_vol)) +
        (0.2 * ZSCORE(macro_tilt / (amihud + 1e-6)))
    )
    
    # Return the ranked wide factor for stable cross-sectional ordering
    return RANK(raw_signal)