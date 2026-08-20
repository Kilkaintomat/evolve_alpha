from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, SCALE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Volume-weighted VWAP divergence
    # Captures liquidity exhaustion via price-vwap spread conditioned by turnover volume
    adv = val.rolling(60).median()
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * (val / (adv + 1e-6))
    
    # 2. Overnight Gap: Information arrival indicator 
    # Conditioned by relative volume to ensure gap-based signal comes from significant liquidity
    gap = (open_p / close.shift(1)) - 1.0
    abnormal_vol = val / (val.rolling(60).mean() + 1e-6)
    signal_gap = gap * abnormal_vol
    
    # 3. Path-Quality: Parkinson volatility regime filter
    # Measure of price range relative to long-term mean volatility
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_ratio = parkinson.rolling(5).mean() / (parkinson.rolling(60).mean() + 1e-6)
    
    # 4. Raw signal calculation
    # Blend components and apply persistence decay instead of EMA
    # Removed beta-neutral residualization to avoid alignment issues observed in B2_net_pnl
    raw_score = (ret + 0.15 * signal_gap - 0.1 * vwap_divergence)
    
    # 5. Decay filter to address high turnover (Target signal_turnover_ann ~ 10)
    # Using 60-day linear decay to improve persistence of the alpha signal
    smoothed_signal = DECAYLINEAR(raw_score, 60)
    
    # 6. Final normalization
    # SCALE preserves magnitude better than RANK, allowing for more granular long-only selection
    return SCALE(smoothed_signal - 0.2 * vol_ratio)