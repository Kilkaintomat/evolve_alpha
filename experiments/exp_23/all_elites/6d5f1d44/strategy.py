from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core components
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    # Use macro data as exogenous environment signals
    brent = panel['brent'].unstack('secid')
    
    # VWAP Pressure: measures buyer exhaustion relative to volume-weighted cost
    # This captures microstructure friction better than simple momentum.
    vwap_pressure = (c / vwap) - 1.0
    
    # Liquidity Normalization: weight by turnover to avoid thin-market noise
    adv60 = TS_MEAN(val, 60)
    liq_adj = val / (adv60 + 1e-9)
    
    # Interaction: Combine pressure with liquidity intensity
    raw_signal = RANK(vwap_pressure) * RANK(liq_adj)
    
    # Macro-Conditioning: align with Brent trend (20-day) to capture regime bias
    # This multiplies the signal by the macro return direction to reduce regime-based noise.
    brent_trend = (brent / SHIFT(brent, 20)) - 1.0
    macro_bias = (brent_trend > 0).astype(float) * 2 - 1
    
    # Volatility Scaling: dampen signals in high-volatility regimes to protect MDD
    # Standardizing against return volatility helps keep rank correlation stable.
    vol_scale = 1.0 / (TS_STD(ret, 20) + 1e-9)
    
    # Smooth with DECAYLINEAR to ensure long-term information horizons (40-60b range)
    # Reduces churn compared to simple rolling means.
    smoothed = DECAYLINEAR(raw_signal * macro_bias * RANK(vol_scale), 40)
    
    # Final ZSCORE ensures cross-sectional rank integrity
    return ZSCORE(smoothed)