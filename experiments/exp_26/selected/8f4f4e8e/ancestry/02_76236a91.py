from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for daily processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Beta-residualized returns isolate firm-specific alpha
    # Shortened beta window to 120 days for better regime sensitivity
    beta = REGBETA(ret, mkt_ret, 120)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Liquidity Risk: Amihud liquidity proxy for price impact capture
    amihud = (resid_ret.abs() / (value + 1e-6)).rolling(60).median()
    
    # 3. Risk-Dampening: Parkinson volatility penalty
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range**2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + parkinson_vol)
    
    # 4. Regime Gates: Using ranked volatility to gate exposure
    usr_trend = (usdrub / usdrub.shift(20)) - 1
    regime_gate_macro = 1.0 - RANK(usr_trend.abs().rolling(60).mean())
    regime_gate_ruonia = 1.0 - RANK(ruonia.diff().abs().rolling(60).mean())
    
    # 5. Integrate Mechanism: Non-linear interaction
    # Combine momentum with liquidity log-scaling and regime-gating
    raw_signal = resid_ret * np.log(amihud + 1.0) * vol_dampener * regime_gate_macro * regime_gate_ruonia
    
    # 6. Smoothing: 80-day EMA for improved recency, targeting lower turnover
    smoothed_signal = EMA(raw_signal, span=80)
    
    # Return RANK to ensure cross-sectional stationarity
    return RANK(smoothed_signal)