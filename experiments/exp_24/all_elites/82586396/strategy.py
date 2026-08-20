from __future__ import annotations
import pandas as pd
from helper import RANK, TS_CORR, DECAYLINEAR, TS_MEAN, TS_MAX, TS_MIN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')  # Accessing exogenous FX data
    
    # 1. Abnormal volume: liquidity spikes identify institutional flow
    # Use 30-day mean for improved regime responsiveness
    avg_vol = TS_MEAN(v, 30)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # 2. Microstructure friction: spread proxy (H/L rolling mean)
    # Captures liquidity risk and trading costs
    spread_proxy = (h / l).rolling(5).mean()
    
    # 3. Price-Volume correlation (60-day)
    # Measures persistent liquidity-driven price pressure
    pv_corr = TS_CORR(RANK(ret), RANK(v), 60)
    
    # 4. Macro tilt: Interaction of individual stock return with USDRUB
    # Helps capture FX-beta regime sensitivity
    macro_tilt = TS_CORR(ret, fx, 20)
    
    # 5. Volatility weight: Parkinson range-based weight
    parkinson_vol = (TS_MAX(h, 20) / (TS_MIN(l, 20) + 1e-9)).rolling(20).mean()
    vol_weight = 1.0 / (parkinson_vol + 1e-9)
    
    # 6. Combined Signal construction
    # Normalize each component with ZSCORE to prevent outlier dominance and combine additively/multiplicatively
    # Using ZSCORE stabilizes the cross-sectional ranking impact
    z_vol = ZSCORE(abnormal_vol)
    z_corr = ZSCORE(pv_corr)
    z_vol_w = ZSCORE(vol_weight)
    z_macro = ZSCORE(macro_tilt)
    
    # Construct final signal using normalized components
    raw_signal = (z_vol * z_corr * z_vol_w) + (z_macro / (spread_proxy + 1e-9))
    
    # 7. Smoothing: 20-day DECAYLINEAR to improve reactivity and horizon
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    
    # 8. Output as Rank for cross-sectional stability
    return RANK(smoothed_signal)