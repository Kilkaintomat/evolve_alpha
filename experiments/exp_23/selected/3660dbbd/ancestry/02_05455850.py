from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro context for signal generation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid') # Exogenous FX context

    # 1. Microstructure signal: Overnight gap + macro-regime interaction
    # Capture jump risk and sensitivity to FX shocks
    gap = (o / c.shift(1)) - 1
    fx_shock = (usdrub / usdrub.shift(5)) - 1
    macro_adjusted_gap = gap * fx_shock
    
    # 2. Flow pressure: Deviation from VWAP measures institutional accumulation
    flow_pressure = (c / (vwap + 1e-8)) - 1
    
    # 3. Liquidity-weighted normalization: Volume/Value ratio
    # Using this to filter out noise from illiquid symbols
    liq_factor = RANK(v / (val + 1e-8))
    
    # 4. Decay-weighted trend: Reducing decay to 25 days for higher responsiveness
    # This addresses the excessive autocorrelation observed in the parent
    raw_signal = DECAYLINEAR(macro_adjusted_gap + flow_pressure, 25)
    
    # 5. Sign-consistency filter to improve Martin ratio consistency
    # Only propagate signal if the recent rolling mean is significant
    signal_conviction = TS_MEAN(raw_signal, 10)
    filtered_signal = raw_signal * (signal_conviction > 0).astype(int)
    
    # 6. Volatility scaling: Use 20-day returns volatility to control risk
    vol_scale = TS_STD(ret, 20)
    scaled_signal = (filtered_signal * liq_factor) / (vol_scale + 1e-8)
    
    # 7. Final cross-sectional rank for market-neutral output
    return RANK(scaled_signal)