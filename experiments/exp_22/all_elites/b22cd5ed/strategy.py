from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack raw data for processing
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['value'].unstack('secid')

    # 1. Beta-neutralization: remove market sensitivity to isolate idiosyncratic alpha
    # Using 252d window ensures stable beta estimate for residual return calculation
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    
    # 2. Structural Momentum: 60-day residual trend to capture persistent alpha
    # EMA(60) reduces noise compared to pure return returns
    trend = EMA(res_ret, 60)
    
    # 3. Microstructure: VWAP Pressure as a proxy for institutional conviction
    # Deviation from vwap indicates execution-driven price trends
    vwap_pressure = c / vwap.replace(0, np.nan) - 1.0
    
    # 4. Macro-conditioned tilt: USDRUB trend as proxy for ruble liquidity regime
    # Multiplicative tilt aligns signal with system-wide liquidity cycles
    macro_tilt = (usdrub / usdrub.shift(20)) - 1.0
    
    # 5. Composite signal: Combine Alpha components
    # Normalize by relative volume to give weight to high-conviction liquidity
    v_conv = vol / TS_MEAN(vol, 60)
    raw_signal = (RANK(trend) - RANK(vwap_pressure)) * RANK(v_conv) * macro_tilt
    
    # 6. Smooth and normalize for cross-section
    # DECAYLINEAR (20d) improves persistence and targets the turnover penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    
    return RANK(smoothed_signal)