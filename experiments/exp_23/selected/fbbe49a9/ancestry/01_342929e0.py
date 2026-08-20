from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Institutional Price Pressure: Volume-weighted imbalance
    # Captured as cross-sectional divergence between close and VWAP scaled by turnover rank
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
    
    # 2. Idiosyncratic Momentum: Residual returns with 252-day decay
    # Reduced horizon to improve responsiveness while maintaining structural persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)
    
    # 3. Amihud Microstructure Shock: Capturing liquidity-based alpha
    # Difference between short-term frictions and long-term liquidity trend
    amihud = (ret.abs() / (val + 1e-6))
    amihud_short = amihud.rolling(5).median()
    amihud_long = amihud.rolling(60).median()
    amihud_shock = amihud_short / (amihud_long + 1e-6)
    
    # 4. Volatility Normalization: Regime-scaling via Parkinson rank
    # Scales the composite signal by local volatility intensity to handle regime shifts
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_rank = RANK(parkinson.rolling(60).mean())
    
    # 5. Signal Integration: Combine momentum, price pressure, and liquidity shocks
    # The microstructure shock acts as a counter-momentum component for uniqueness
    raw_signal = (momentum - 0.15 * price_imbalance - 0.1 * amihud_shock) / (vol_rank + 0.1)
    
    # 6. Smooth Liquidity Filter: Sigmoid on current vs median Amihud
    # Replaces binary thresholds to provide continuous signal attenuation for illiquid names
    liq_delta = amihud - amihud_long
    liq_filter = 1.0 / (1.0 + np.exp(5 * (liq_delta - liq_delta.rolling(20).median())))
    
    final_signal = raw_signal * liq_filter
    
    # 7. Final cross-sectional normalization for stable rank ordering
    return ZSCORE(final_signal)