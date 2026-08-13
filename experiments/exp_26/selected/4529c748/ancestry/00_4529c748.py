from __future__ import annotations
import pandas as pd
from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK, RSQUARE_T, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core features for vector-based calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    # Calculate Amihud liquidity measure: abs_ret / volume, higher is less liquid
    amihud = ret.abs() / (v + 1e-12)
    
    # 1. Overnight Gap: capture microstructure information separate from trend momentum
    gap = (o / SHIFT(c, 1)) - 1
    
    # 2. Intraday Pressure: divergence between close and VWAP (amplified weight)
    intraday = (c / (vwap + 1e-12)) - 1
    
    # 3. Abnormal Volume: normalized liquidity intensity using 60-day mean for stability
    avg_vol = TS_SUM(v, 60) / 60
    abnormal_vol = v / (avg_vol + 1e-12)
    
    # 4. Composite signal combining gap and intraday pressure with adjusted weights
    # Intraday pressure weight increased to 0.6 from 0.4 
    raw_alpha = (gap * 0.4 + intraday * 0.6) * abnormal_vol
    
    # 5. Path Quality Filter: Weight signals by trend R-squared to favor conviction
    trend_strength = RSQUARE_T(c, 60)
    filtered_alpha = raw_alpha * trend_strength
    
    # 6. Apply decay-linear smoothing instead of EMA to reduce lag and improve responsiveness
    # 30-day window provides a balance between persistence and turnover
    smoothed = DECAYLINEAR(filtered_alpha, 30)
    
    # 7. Apply Amihud dampener: divide by (1 + liquidity_risk) to penalize illiquid names
    liquidity_dampener = 1.0 + ZSCORE(amihud.rolling(20).mean())
    dampened_alpha = smoothed / (liquidity_dampener + 1e-12)
    
    # 8. Volatility-normalized dampening to stabilize signal against transient regimes
    signal_vol = TS_STD(dampened_alpha, 60)
    z_signal = dampened_alpha / (signal_vol + 1e-12)
    
    # Final cross-sectional rank for beta-neutral book construction
    return z_signal.rank(axis=1, pct=True).subtract(0.5)