from __future__ import annotations
import pandas as pd
from helper import RANK, TS_CORR, DECAYLINEAR, TS_MEAN, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Abnormal volume: liquidity spikes identify institutional flow
    # Use 60-day mean for a stable baseline
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # 2. Microstructure friction: spread proxy (Corwin-Schultz simplified)
    # Captures liquidity risk and trading costs which often predict reversals
    spread_proxy = (h / l).rolling(5).mean()
    
    # 3. Price-Volume correlation (60-day)
    # Measures persistent liquidity-driven price pressure
    pv_corr = TS_CORR(RANK(ret), RANK(v), 60)
    
    # 4. Filter: Parkinson volatility to exclude noisy, unstable instruments
    # (ln(H/L))^2 is a classic range-based volatility estimator
    parkinson_vol = (TS_MAX(h, 20) / TS_MIN(l, 20)).rolling(20).mean()
    vol_weight = 1.0 / (parkinson_vol + 1e-9)
    
    # 5. Combined Signal: Pressure, Liquidity, and Quality
    # Combine microstructure friction with volume and correlation flow
    raw_signal = RANK(abnormal_vol) * pv_corr * vol_weight / (spread_proxy + 1e-9)
    
    # 6. Smoothing: Use 20-day DECAYLINEAR to improve reactivity
    # Reducing the window improves the information horizon (ic_decay_horizon_raw)
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    
    # 7. Output: Rank ensures stability for the long-only book
    return RANK(smoothed_signal)